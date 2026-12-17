"""AnkiConnect v6 writes, with a local write-ahead receipt per batch."""
import fcntl
import http.client
import json
import os
from pathlib import Path
import tempfile

DECK = "AI Staging"
RECEIPTS = Path(__file__).resolve().parents[1] / ".anki-private" / "receipts"


class Failure(Exception):
    """Only fixed, public error codes belong in output or receipts."""


class Incomplete(Failure):
    """The owner must reconcile this batch before further writes."""


def require(condition, code):
    if not condition:
        raise Failure(code)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate_key")
    return obj


def connect(port):
    key = os.environ.get("ANKICONNECT_API_KEY")

    def call(action, **params):
        payload = dict(action=action, version=6, params=params)
        if key:
            payload["key"] = key
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            conn.request("POST", "/", json.dumps(payload), {"Content-Type": "application/json"})
            response = conn.getresponse()
            require(response.status == 200, "http_error")
            data = json.loads(response.read(), object_pairs_hook=unique_object)
        except (OSError, http.client.HTTPException):
            raise Failure("connection_error") from None
        except (ValueError, RecursionError):
            raise Failure("invalid_response") from None
        finally:
            conn.close()
        require(isinstance(data, dict) and set(data) == {"result", "error"}, "invalid_response")
        require(data["error"] is None, "api_error")
        return data["result"]

    call.port = port
    return call


def is_id(value):
    return type(value) is int and value > 0


def names(values):
    return isinstance(values, list) and all(isinstance(s, str) for s in values)


def preflight(call):
    version = call("version")
    require(is_id(version) and version >= 6, "unsupported_version")
    models = call("modelNames")
    require(names(models) and "Basic" in models, "missing_basic")
    require(call("modelFieldNames", modelName="Basic") == ["Front", "Back"], "wrong_fields")
    templates = call("modelTemplates", modelName="Basic")
    require(isinstance(templates, dict) and len(templates) == 1, "expected_one_template")
    template = next(iter(templates.values()))
    require(isinstance(template, dict) and all(isinstance(template.get(k), str)
            and template[k].strip() for k in ("Front", "Back")), "invalid_template")
    decks = call("deckNames")
    require(names(decks), "invalid_decks")
    require(DECK in decks or all(d.casefold() != DECK.casefold() for d in decks),
            "staging_case_conflict")
    return decks


def verify(call, notes, ids):
    rows = call("notesInfo", notes=ids)
    require(isinstance(rows, list) and len(rows) == len(ids), "invalid_readback")
    cards = []
    for row, note, nid in zip(rows, notes, ids):
        require(isinstance(row, dict) and is_id(row.get("noteId")) and row["noteId"] == nid
                and row.get("modelName") == "Basic", "note_mismatch")
        fields = row.get("fields")
        require(isinstance(fields, dict) and fields.keys() == note["fields"].keys()
                and all(isinstance(fields[k], dict) and fields[k].get("value") == v
                        for k, v in note["fields"].items()), "field_mismatch")
        tags = row.get("tags")
        require(names(tags) and sorted(tags) == sorted(note["tags"]), "tag_mismatch")
        linked = row.get("cards")
        require(isinstance(linked, list) and len(linked) == 1 and is_id(linked[0]), "card_mismatch")
        cards.extend(linked)
    require(len(set(cards)) == len(ids), "card_mismatch")
    rows = call("cardsInfo", cards=cards)
    require(isinstance(rows, list) and len(rows) == len(cards), "invalid_readback")
    for row, cid, nid in zip(rows, cards, ids):
        require(isinstance(row, dict) and is_id(row.get("cardId")) and row["cardId"] == cid
                and is_id(row.get("note")) and row["note"] == nid
                and row.get("deckName") == DECK, "deck_or_card_mismatch")
    return cards


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def save(path, state, phase, **updates):
    state.update(phase=phase, **updates)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        json.dump(state, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)
    sync_dir(path.parent)


def complete_ids(values, count):
    return (isinstance(values, list) and len(values) == count
            and all(map(is_id, values)) and len(set(values)) == count)


def previous_result(path, digest, count):
    try:
        state = json.loads(path.read_text(), object_pairs_hook=unique_object)
    except (ValueError, RecursionError, Failure):
        raise Incomplete("reconciliation_needed") from None
    if (isinstance(state, dict) and state.get("sha256") == digest
            and state.get("phase") == "complete" and state.get("count") == count
            and complete_ids(state.get("noteIds"), count)
            and complete_ids(state.get("cardIds"), count)):
        return dict(phase="already_complete", noteIds=state["noteIds"], cardIds=state["cardIds"])
    raise Incomplete("reconciliation_needed")


def publish(cards, digest, port):
    os.umask(0o077)
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    sync_dir(RECEIPTS.parent.parent)
    sync_dir(RECEIPTS.parent)
    path = RECEIPTS / (digest + ".json")
    with path.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Incomplete("reconciliation_needed") from None
        if path.exists():
            return previous_result(path, digest, len(cards))

        notes = [dict(modelName="Basic", deckName=DECK, tags=c["tags"],
                      fields=dict(Front=c["front"], Back=c["back"]),
                      options=dict(allowDuplicate=False)) for c in cards]
        state = dict(sha256=digest, count=len(notes), noteIds=[])
        try:
            return submit(connect(port), path, state, notes)
        except Failure as exc:
            if "phase" not in state:  # No write was attempted.
                raise
            phase = state["phase"]
            outcome = {"verifying": "incomplete", "deck_created": "incomplete",
                       "partial": "partial"}.get(phase, "uncertain")
            save(path, state, outcome, failedAt=phase, error=str(exc))
            raise Incomplete(str(exc)) from None


def submit(call, path, state, notes):
    if DECK not in preflight(call):
        save(path, state, "createDeck")
        deck_id = call("createDeck", deck=DECK)
        require(is_id(deck_id), "invalid_deck_id")
        save(path, state, "deck_created", deckId=deck_id)
        decks = call("deckNames")
        require(names(decks) and DECK in decks, "missing_staging")
    allowed = call("canAddNotes", notes=notes)
    require(isinstance(allowed, list) and len(allowed) == len(notes)
            and all(v is True for v in allowed), "cannot_add")
    save(path, state, "addNotes")
    ids = call("addNotes", notes=notes)
    if not complete_ids(ids, len(notes)):
        if isinstance(ids, list):
            slots = [n if is_id(n) else None for n in ids]
            save(path, state, "partial", noteIds=slots)
            known = [n for n in slots if n is not None]
            # Only a full-length response preserves input positions reliably.
            if len(slots) == len(notes) and known and len(set(known)) == len(known):
                subset = [note for note, nid in zip(notes, slots) if nid is not None]
                try:
                    state["cardIds"] = verify(call, subset, known)
                except Failure as exc:
                    state["readbackError"] = str(exc)
        raise Failure("partial_write")
    save(path, state, "verifying", noteIds=ids)
    card_ids = verify(call, notes, ids)
    save(path, state, "complete", cardIds=card_ids)
    return dict(phase="complete", noteIds=ids, cardIds=card_ids)
