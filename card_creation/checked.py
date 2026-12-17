"""Review-bound AnkiConnect actions. Every mutation has one durable pending slot."""
import base64
from datetime import datetime, timezone
import difflib
import json
import re
from html.parser import HTMLParser

if __package__:
    from . import anki_sync
    from .anki_publish import (DECK, Failure, Incomplete, complete_ids, is_id, names, require,
                               save, unique_object)
    from .rich import fingerprint, private_bytes, sha
else:
    import anki_sync
    from anki_publish import (DECK, Failure, Incomplete, complete_ids, is_id, names, require,
                              save, unique_object)
    from rich import fingerprint, private_bytes, sha


FIELDS = {"Basic": ["Front", "Back"], "Cloze": ["Text", "Back Extra"]}
TEMPLATES = {"Basic": ("{{Front}}", "{{FrontSide}}<hrid=answer>{{Back}}"),
             "Cloze": ("{{cloze:Text}}", "{{cloze:Text}}<br>{{BackExtra}}")}
STATE = "ord factor interval type queue due reps lapses left flags".split()


def profile_check(call, profile):
    require(profile and call("getActiveProfile") == profile, "wrong_profile")


def target_info(call, notes, profile):
    version = call("version")
    require(is_id(version) and version >= 6, "unsupported_version")
    profile_check(call, profile)
    available = call("modelNames")
    require(names(available), "invalid_models")
    models = {}
    for model in sorted({n["modelName"] for n in notes}):
        require(model in available and call("modelFieldNames", modelName=model) == FIELDS[model],
                "wrong_model_or_fields")
        templates = call("modelTemplates", modelName=model)
        require(isinstance(templates, dict) and len(templates) == 1, "expected_one_template")
        template = next(iter(templates.values()))
        require(isinstance(template, dict) and set(template) == {"Front", "Back"} and
                all(isinstance(template[k], str) for k in template), "invalid_template")
        # Never execute arbitrary template HTML, scripts or remote CSS in the preview.
        normalized = tuple(re.sub(r"\s+", "", template[k]) for k in ("Front", "Back"))
        require(normalized == TEMPLATES[model], "unsupported_template")
        style = call("modelStyling", modelName=model)
        css = style.get("css") if isinstance(style, dict) else None
        require(isinstance(css, str) and css.strip() and re.fullmatch(r"""[\w\s.,:#{};'"%-]+""", css)
                and not re.search(r"visibility|display|opacity|position|overflow|transform", css, re.I),
                "unsupported_model_css")
        models[model] = dict(template, css=css)
    decks = call("deckNames")
    require(names(decks) and all(d == DECK or d.casefold() != DECK.casefold() for d in decks),
            "invalid_decks")
    return dict(profile=profile, version=version, models=models), DECK in decks


def media_hash(call, name):
    data = call("retrieveMediaFile", filename=name)
    if data is False:
        return None
    require(isinstance(data, str) and data, "invalid_media_response")
    try:
        return sha(base64.b64decode(data, validate=True))
    except ValueError:
        raise Failure("invalid_media_response") from None


class MediaRefs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("src", "href", "poster", "data"):
                require(tag in ("img", "link") and value and re.fullmatch(r"[\w. -]+", value),
                        "unsupported_existing_media")
                self.refs.add(value)


def references(fields):
    parser = MediaRefs()
    for text in fields.values():
        require(not re.search(r"\[sound:|url\s*\(|@import|srcset|<svg|<object|<audio|<video", text, re.I),
                "unsupported_existing_media")
        parser.feed(text)
    parser.close()
    return parser.refs


def snapshot(call, note, nid, profile):
    rows = call("notesInfo", notes=[nid])
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict), "invalid_readback")
    row = rows[0]
    model = note["modelName"]
    require(is_id(row.get("noteId")) and row["noteId"] == nid and row.get("modelName") == model
            and row.get("profile", profile) == profile and names(row.get("tags")), "note_mismatch")
    fields = row.get("fields")
    require(isinstance(fields, dict) and fields.keys() == note["fields"].keys() and
            all(isinstance(v, dict) and isinstance(v.get("value"), str) for v in fields.values()),
            "invalid_fields")
    ids = row.get("cards")
    require(complete_ids(ids, len(note["ordinals"])), "card_count_mismatch")
    ids.sort()
    rows = call("cardsInfo", cards=ids)
    require(isinstance(rows, list) and len(rows) == len(ids), "invalid_cards")
    cards = []
    for cid, card in zip(ids, rows):
        require(isinstance(card, dict) and is_id(card.get("cardId")) and card["cardId"] == cid
                and is_id(card.get("note")) and card["note"] == nid and card.get("modelName") == model
                and isinstance(card.get("deckName"), str) and card["deckName"]
                and all(type(card.get(k)) is int for k in STATE), "card_mismatch")
        cards.append({k: card[k] for k in ["cardId", "deckName", *STATE]})
    require(sorted(c["ord"] for c in cards) == note["ordinals"], "ordinal_mismatch")
    state = dict(noteId=nid, modelName=model, tags=sorted(row["tags"]), cards=cards,
                 fields={k: v["value"] for k, v in fields.items()})
    if note["action"] == "update":
        history = call("getReviewsOfCards", cards=ids)
        require(isinstance(history, dict) and set(history) == set(map(str, ids)) and all(
            isinstance(entries, list) and all(isinstance(r, dict) for r in entries)
            for entries in history.values()), "invalid_history")
        state["history"] = history
    return state


def plan_target(call, notes, profile, media):
    target, staging = target_info(call, notes, profile)
    for item in notes:
        if item["action"] != "update":
            continue
        before = snapshot(call, item, item["noteId"], profile)
        require(before["fields"] != item["fields"], "unchanged_update")
        require(not item["tags"] or sorted(item["tags"]) == before["tags"], "tag_change")
        item["tags"] = before["tags"]
        old_refs = references(before["fields"])
        require(not item.get("preserve") or item["preserve"] in old_refs, "unknown_original_media")
        require(old_refs <= references(item["fields"]) and old_refs <= media.keys(), "media_removed")
        for name in old_refs:
            require(media_hash(call, name) == sha(media[name]), "existing_media_changed")
        item["before"] = before
        item["originalMedia"] = sorted(old_refs)
        item["diff"] = {k: list(difflib.unified_diff(v.splitlines(keepends=True),
                         item["fields"][k].splitlines(keepends=True), fromfile="before", tofile="staged"))
                        for k, v in before["fields"].items()}
    return dict(target, createDeck=not staging, port=call.port)


def staged(before):
    return dict(before, cards=[dict(card, deckName=DECK) for card in before["cards"]])


def note_payload(item):
    return dict(deckName=DECK, modelName=item["modelName"], fields=item["fields"],
                tags=item["tags"], options={"allowDuplicate": False})


def identity_ids(call, item):
    result = call("findNotes", query="tag:ap::" + item["identity"])
    require(result == [] or complete_ids(result, 1), "identity_conflict")
    return result


def verify_note(call, item, profile, ids, moving=False):
    if item["action"] == "create":
        found = identity_ids(call, item)
        require(found and (ids is None or ids == found), "identity_mismatch")
        nid = found[0]
    else:
        nid = item["noteId"]
    actual = snapshot(call, item, nid, profile)
    if item["action"] == "update":
        expected = staged(item["before"])
        if not moving:
            expected["fields"] = item["fields"]
        require(actual == expected, "update_or_history_mismatch")
    else:
        require(actual["fields"] == item["fields"] and actual["tags"] == sorted(item["tags"])
                and all(c["deckName"] == DECK for c in actual["cards"]), "note_readback_mismatch")
    return dict(noteId=nid, cardIds=[c["cardId"] for c in actual["cards"]])


def steps(plan):
    if plan["target"]["createDeck"]:
        yield "createDeck", None
    for name in sorted(plan["media"]):
        yield "storeMediaFile", name
    for i, item in enumerate(plan["notes"]):
        if item["action"] == "create":
            yield "addNotes", i
        else:
            if staged(item["before"]) != item["before"]:
                yield "changeDeck", i
            yield "updateNoteFields", i


def verify_step(call, plan, action, key, returned=None):
    if action == "createDeck":
        decks = call("deckNames")
        require(names(decks) and DECK in decks, "missing_staging")
    elif action == "storeMediaFile":
        require(media_hash(call, key) == plan["media"][key], "media_mismatch")
    else:
        return verify_note(call, plan["notes"][key], plan["target"]["profile"],
                           returned, moving=action == "changeDeck")
    return {}


def check_progress(call, state, operations):
    """Check every completed operation and every untouched update before the next write."""
    plan = state["plan"]
    done = state["done"]
    target, exists = target_info(call, plan["notes"], plan["target"]["profile"])
    if "port" in plan["target"]:  # Older previews only bound the profile and model snapshot.
        target["port"] = call.port
    require(dict(target, createDeck=plan["target"]["createDeck"]) == plan["target"], "target_changed")
    require(exists or (not done and plan["target"]["createDeck"]), "missing_staging")
    completed = operations[:len(done)]
    for (action, key), result in zip(completed, done):
        if action == "changeDeck" and ("updateNoteFields", key) in completed:
            continue
        require(verify_step(call, plan, action, key) == result, "receipt_mismatch")
    for i, item in enumerate(plan["notes"]):
        if item["action"] == "create":
            if ("addNotes", i) not in completed:
                require(not identity_ids(call, item), "already_exists")
        elif ("changeDeck", i) not in completed and ("updateNoteFields", i) not in completed:
            require(snapshot(call, item, item["noteId"], target["profile"]) == item["before"],
                    "original_changed")
    for name, digest in plan["media"].items():
        original = any(name in item.get("originalMedia", []) for item in plan["notes"])
        actual = media_hash(call, name)
        require(actual == digest or (actual is None and not original), "media_conflict")
    return exists


def check_creates(call, plan, remaining):
    notes = [note_payload(plan["notes"][i]) for action, i in remaining if action == "addNotes"]
    if notes:
        allowed = call("canAddNotes", notes=notes)
        require(isinstance(allowed, list) and len(allowed) == len(notes) and
                all(value is True for value in allowed), "cannot_add")


def write_step(call, path, state, action, key, media):
    plan = state["plan"]
    profile = plan["target"]["profile"]
    params = {}
    if action == "storeMediaFile":
        existing = media_hash(call, key)
        if existing == plan["media"][key]:
            return {}
        require(existing is None and not any(key in n.get("originalMedia", [])
                                            for n in plan["notes"]), "media_conflict")
        params = dict(filename=key, data=base64.b64encode(media[key]).decode("ascii"))
    elif action == "createDeck":
        params = dict(deck=DECK)
    else:
        item = plan["notes"][key]
        if action == "addNotes":
            params = dict(notes=[note_payload(item)])
            allowed = call("canAddNotes", **params)
            require(isinstance(allowed, list) and len(allowed) == 1 and allowed[0] is True,
                    "cannot_add")
            require(not identity_ids(call, item), "already_exists")
        else:
            expected = item["before"] if action == "changeDeck" else staged(item["before"])
            require(snapshot(call, item, item["noteId"], profile) == expected, "original_changed")
            if action == "changeDeck":
                params = dict(cards=[c["cardId"] for c in expected["cards"]], deck=DECK)
            else:
                params = dict(note=dict(id=item["noteId"], fields=item["fields"]))
    profile_check(call, profile)
    checkpoint(path, state, "attempting", pending=[action, key], returned=None)
    result = call(action, **params)
    if action == "addNotes":
        require(complete_ids(result, 1), "partial_write")
        checkpoint(path, state, "verifying", returned=result)
    elif action == "storeMediaFile":
        require(result == key, "media_renamed")
    elif action == "createDeck":
        require(is_id(result), "invalid_deck_id")
    else:
        require(result is None, "unexpected_response")
    return verify_step(call, plan, action, key, state["returned"])


def checkpoint(path, state, phase, **changes):
    state.pop("error", None)
    state.update(changes, phase=phase)
    state.setdefault("events", []).append(dict(at=datetime.now(timezone.utc).isoformat(),
        phase=phase, pending=state["pending"], completed=len(state["done"]),
        returned=state["returned"], error=state.get("error")))
    if "sync" in state:
        state["events"][-1]["sync"] = state["sync"].copy()
    state.pop("checksum", None)
    state["checksum"] = fingerprint(state)
    save(path, state, phase)


def receipt(path):
    try:
        obj = json.loads(private_bytes(path), object_pairs_hook=unique_object)
        checksum = obj.pop("checksum")
        require(checksum == fingerprint(obj) and obj["token"] == path.stem == fingerprint(obj["plan"])
                and isinstance(obj["done"], list) and isinstance(obj["plan"]["notes"], list),
                "invalid_receipt")
        operations = list(steps(obj["plan"]))
        n = len(obj["done"])
        require(n <= len(operations) and (obj["phase"] != "complete" or n == len(operations))
                and (obj["pending"] is None or (n < len(operations)
                and obj["pending"] == list(operations[n]))), "invalid_receipt")
        if "sync" in obj or "publicationVerified" in obj:
            sync = obj["sync"]
            require(obj["publicationVerified"] is True and n == len(operations)
                    and obj["phoneVerified"] is False
                    and isinstance(sync["requested"], bool) and isinstance(sync["confirmed"], bool)
                    and (not sync["requested"] or (obj["connectPort"] and obj["syncPort"]))
                    and (sync["job_id"] is None or (sync["requested"] and anki_sync.valid_id(sync["job_id"])))
                    and (obj["phase"] == "complete") == sync["confirmed"]
                    and (not sync["confirmed"] or anki_sync.confirmed(sync)), "invalid_receipt")
        return obj
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, Failure):
        raise Incomplete("invalid_receipt") from None


def summary(state, phase):
    records = [r for (op, _), r in zip(steps(state["plan"]), state["done"])
               if op in ("addNotes", "updateNoteFields")]
    return dict(ok=True, phase=phase, token=state["token"], noteIds=[r["noteId"] for r in records],
                cardIds=[cid for r in records for cid in r["cardIds"]],
                publicationVerified=state.get("publicationVerified", False),
                sync=state.get("sync", anki_sync.pending()), phoneVerified=False)


def finish(call, path, state, reconcile):
    if "sync" not in state:
        checkpoint(path, state, "published", publicationVerified=True, phoneVerified=False,
                   sync=anki_sync.pending())
    sync = state["sync"]
    if reconcile:
        if sync["confirmed"]:
            return summary(state, "verified_complete")
        return dict(summary(state, "sync_pending"), ok=False, error=sync["error"] or "sync_required")
    try:
        anki_sync.finalize(sync, state["syncPort"],
                           lambda: profile_check(call, state["plan"]["target"]["profile"]),
                           lambda phase: checkpoint(path, state, phase))
    except Failure as exc:
        sync["error"] = str(exc)
        checkpoint(path, state, "sync_incomplete", error=str(exc))
        return dict(summary(state, "sync_incomplete"), ok=False, error=str(exc),
                    reconciliationNeeded=sync["requested"] and sync["job_id"] is None)
    checkpoint(path, state, "complete")
    return summary(state, "complete")


def execute(call, folder, token, plan=None, media=None, review=None, reconcile=False,
            sync_port=anki_sync.DEFAULT_PORT):
    require(1 <= sync_port <= 65535, "invalid_sync_port")
    path = folder / (token + ".json")
    if path.exists():
        state = receipt(path)
        require(reconcile or (state["plan"] == plan and state["review"] == review),
                "receipt_plan_or_review_changed")
        require(state.get("connectPort", call.port) == call.port and
                (reconcile or state.get("syncPort", sync_port) == sync_port), "target_changed")
        state.setdefault("connectPort", call.port)
        if not reconcile:
            state.setdefault("syncPort", sync_port)
        if state.get("publicationVerified") or state["phase"] == "complete":
            # A pre-upgrade "complete" attests only to note and media publication.
            if state.get("sync", {}).get("confirmed") and not reconcile:
                return summary(state, "already_complete")
            if reconcile or not state.get("sync", {}).get("requested"):
                try:
                    check_progress(call, state, list(steps(state["plan"])))
                except Failure as exc:
                    raise Incomplete(str(exc)) from None
            return finish(call, path, state, reconcile)
        if (state["pending"] or state["phase"] == "partial") and not reconcile:
            raise Incomplete("reconciliation_needed")
    else:
        require(not reconcile, "missing_receipt")
        require(token == fingerprint(plan), "invalid_plan_digest")
        for previous in folder.glob("*.json"):
            other = receipt(previous)
            if other["phase"] != "complete":
                raise Incomplete("unfinished_batch")
            created = {n["identity"] for n in other["plan"]["notes"] if n["action"] == "create"}
            require(not any(n["action"] == "create" and n["identity"] in created
                            for n in plan["notes"]), "previously_created")
        state = dict(token=token, plan=plan, review=review, done=[], pending=None, returned=None,
                     connectPort=call.port, syncPort=sync_port)
    plan = state["plan"]
    operations = list(steps(plan))
    try:
        if state["pending"]:
            profile_check(call, plan["target"]["profile"])
            action, key = operations[len(state["done"])]
            require(state["pending"] == [action, key], "invalid_receipt")
            verified = verify_step(call, plan, action, key, state["returned"])
            state["done"].append(verified)
            checkpoint(path, state, "verified", pending=None, returned=None)
        exists = check_progress(call, state, operations)
        if not reconcile:
            remaining = operations[len(state["done"]):]
            if exists:
                check_creates(call, plan, remaining)
            for action, key in remaining:
                if action == "createDeck" and exists:
                    result = {}
                else:
                    result = write_step(call, path, state, action, key, media)
                state["done"].append(result)
                checkpoint(path, state, "verified", pending=None, returned=None)
                if action == "createDeck" and not exists:
                    check_creates(call, plan, remaining)
            check_progress(call, state, operations)
        if len(state["done"]) < len(operations):
            checkpoint(path, state, "ready_to_resume")
            return summary(state, "ready_to_resume")
    except Failure as exc:
        if not path.exists():
            raise
        checkpoint(path, state, "uncertain" if state["pending"] else "partial", error=str(exc))
        raise Incomplete(str(exc)) from None
    return finish(call, path, state, reconcile)
