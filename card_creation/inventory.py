"""Read-only note inventory and lexical evidence for agent review."""
import hashlib
import html
import json
import re

if __package__:
    from .anki_publish import Failure, connect as _connect, is_id, unique_object
else:
    from anki_publish import Failure, connect as _connect, is_id, unique_object

FIELDS = ("front", "back", "purpose")
NOTICE = ("Lexical evidence only. Novelty remains unresolved even without matches. "
          "Review equivalent cues, answers and purposes, including synonyms and notation.")


def anki_read(port, action, params):
    if action not in ("findNotes", "notesInfo"):
        raise ValueError("read-only inventory action required")
    if not 1 <= port <= 65535:
        raise ValueError("invalid AnkiConnect port")
    if action == "findNotes":
        query = params.get("query")
        # Simple positive searches only. Reject blank, wildcard and regex scopes.
        if (not nonblank(query) or re.search(r'[*()\\]|\bor\b|(?:^|\s)-|\bre:', query, re.I)
                or not re.search(r"[^\W_]", re.sub(r"\b\w+:", "", query))):
            raise ValueError("use a specific positive Anki query without wildcards, regex or OR")
    else:
        ids = params.get("notes")
        if not isinstance(ids, list) or not 1 <= len(ids) <= 100 or not all(map(is_id, ids)):
            raise ValueError("expected a bounded list of note IDs")
    try:
        return _connect(port)(action, **params)
    except Failure as exc:
        raise ValueError(f"Anki inventory unavailable ({exc}), retry or supply an export") from None


def nonblank(text):
    return isinstance(text, str) and text.strip() and not re.search(r"[\x00\ud800-\udfff]", text)


def note_fields(note):
    fields = note.get("fields")
    if not isinstance(fields, dict):
        raise ValueError("missing Anki fields")
    values = {}
    for name, field in fields.items():
        if not isinstance(field, dict) or not isinstance(field.get("value"), str):
            raise ValueError("invalid Anki field")
        if nonblank(field["value"]):
            values[name.casefold()] = field["value"]
    result = {}
    for key, aliases in (("front", ("front", "question", "text")),
                         ("back", ("back", "answer", "back extra")), ("purpose", ("purpose",))):
        for alias in aliases:
            if alias in values:
                result[key] = values[alias]
                break
    if "front" not in result:
        raise ValueError("unsupported note fields, supply a mapped export")
    return result


def live_notes(query, port):
    ids = anki_read(port, "findNotes", {"query": query})
    if not isinstance(ids, list) or not all(map(is_id, ids)) or len(set(ids)) != len(ids):
        raise ValueError("invalid findNotes response")
    if len(ids) > 500:
        raise ValueError("over 500 notes, narrow the query")
    ids.sort()
    notes = {}
    for offset in range(0, len(ids), 100):
        batch = ids[offset:offset + 100]
        rows = anki_read(port, "notesInfo", {"notes": batch})
        if not isinstance(rows, list) or len(rows) != len(batch):
            raise ValueError("incomplete notesInfo response")
        for row in rows:
            nid = row.get("noteId") if isinstance(row, dict) else None
            if not is_id(nid) or nid not in batch or nid in notes:
                raise ValueError("unexpected notesInfo ID")
            notes[nid] = note_fields(row)
    return {f"note:{nid}": dict(origin="anki", **notes[nid]) for nid in ids}


def exported(file):
    if not file.is_file():
        raise ValueError("expected local note export")
    try:
        rows = json.loads(file.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    except Failure:
        raise ValueError("duplicate export key") from None
    if not isinstance(rows, list):
        raise ValueError("expected note export array")
    notes = {}
    for row in rows:
        nid = row.get("id") if isinstance(row, dict) else None
        if (not (is_id(nid) or nonblank(nid)) or not nonblank(row.get("front"))
                or row.keys() - {"id", *FIELDS} or f"note:{nid}" in notes
                or not all(nonblank(row[k]) for k in FIELDS if k in row)):
            raise ValueError("invalid or duplicate export note")
        notes[f"note:{nid}"] = dict(origin="export", **{k: row[k] for k in FIELDS if k in row})
    return notes


def draft_id(job, draft):
    if "id" in draft:
        return f"draft:{job}:id:" + draft["id"]
    return f"draft:{job}:front:" + hashlib.sha256(draft["front"].encode()).hexdigest()


def terms(text):
    plain = html.unescape(re.sub(r"</?[A-Za-z][^>]*>", " ", text))
    return set(re.findall(r"\w+", plain.casefold())) - set(
        "a an and are do does for from how in is of the to what when which you".split())


def compare(args, job, pending, batch, sections):
    current = pending[job]
    if batch:
        current.update(batch)
    targets = [draft_id(job, d) for d in (batch or current).values()]
    candidates = {draft_id(key, draft): dict(origin="draft", **draft)
                  for key, drafts in pending.items() for draft in drafts.values()}
    if not targets and (not args.inventory or args.export or args.query is not None):
        raise ValueError("import provisional drafts or supply --batch first")
    if args.port is not None and args.query is None:
        raise ValueError("--port requires a scoped --query")
    if args.export:
        candidates.update(exported(args.export))
    if args.query is not None:
        candidates.update(live_notes(args.query, 8765 if args.port is None else args.port))
    for path in args.inventory:
        if not path.is_file():
            raise ValueError("expected a local inventory file")
        data = path.read_bytes()
        key = hashlib.sha256(data).hexdigest()
        for n, line in enumerate(data.decode("utf-8-sig").splitlines(), 1):
            if line.strip():
                candidates[f"text:{key}:{n}"] = dict(origin="text", front=line)
    tokens = {key: {k: terms(value[k]) for k in FIELDS if k in value}
              for key, value in candidates.items()}
    if not targets:  # Compatibility for positional text files before drafting.
        targets = ["source"]
        tokens["source"] = {"front": terms(" ".join(s["text"] for s in sections))}
    for key, candidate in candidates.items():
        if candidate["origin"] == "draft":
            for field, value in (("code", "text"), ("image", "alt")):
                spec = candidate.get(field)
                if isinstance(spec, dict) and isinstance(spec.get(value), str):
                    tokens[key][field] = terms(spec[value])
    matches = []
    for target in targets:
        for key, candidate in candidates.items():
            if key == target:
                continue
            evidence = {}
            for left, words in tokens[target].items():
                for right, other in tokens[key].items():
                    shared = words & other
                    if shared:
                        label = left if left == right else f"{left}->{right}"
                        evidence[label] = sorted(shared)
            if evidence:
                match = dict(target=target, candidate=key, evidence=evidence,
                             terms=sorted(set().union(*evidence.values())))
                if candidate["origin"] == "text":
                    match["text"] = candidate["front"][:300]
                matches.append(match)
    matches.sort(key=lambda m: (-len(m["terms"]), m["target"], m["candidate"]))
    return dict(targets=targets, candidates=candidates, matches=matches, notice=NOTICE,
                collection_checked=args.query is not None or bool(args.export))
