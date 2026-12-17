"""Receipts and fail-closed recovery using real loopback HTTP and explicit test doubles."""
import base64
from http.server import HTTPServer
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest

from card_creation import checked, rich
from card_creation.anki_publish import connect, DECK, Failure, Incomplete
from tests.test_cli import Handler
from tests.test_rich import draft


class Checked(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.media = {}
        self.notes = [rich.compile_note(self.path, draft(), self.media)]
        self.overrides = {}
        self.created = []
        self.http = HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(self.http.server_close)
        self.http.calls = []
        self.http.respond = self.respond
        Thread(target=self.http.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(self.http.shutdown)
        self.call = connect(self.http.server_port)
        self.target = checked.plan_target(self.call, self.notes, "fixture", {})
        self.card = dict(cardId=32, note=12, modelName="Basic", deckName=DECK,
                         **{k: 0 for k in checked.STATE})
        self.actions = []

    def plan(self):
        return dict(notes=self.notes, target=self.target,
                    media={n: rich.sha(v) for n, v in self.media.items()})

    def execute(self, reconcile=False):
        plan = self.plan()
        token = rich.fingerprint(plan)
        self.receipt = self.path / (token + ".json")
        return checked.execute(self.call, self.path, token, plan, self.media, {}, reconcile=reconcile)

    def respond(self, req):
        action = req["action"]
        if action in ("addNotes", "storeMediaFile", "changeDeck", "updateNoteFields"):
            self.actions.append(action)
        if action in self.overrides:
            return dict(result=self.overrides[action], error=None)
        if action == "addNotes":
            self.created = [12]
        note = self.notes[0]
        result = dict(
            version=6, getActiveProfile="fixture", modelNames=["Basic"], deckNames=[DECK],
            modelFieldNames=["Front", "Back"], modelStyling={"css": ".card {color:black;}"},
            modelTemplates={"main": dict(Front="{{Front}}", Back="{{FrontSide}}<hr id=answer>{{Back}}")},
            findNotes=self.created, canAddNotes=[True], addNotes=[12], retrieveMediaFile=False,
            storeMediaFile=req["params"].get("filename"),
            notesInfo=[dict(noteId=12, modelName="Basic", cards=[32], tags=note["tags"],
                            fields={k: {"value": v} for k, v in note["fields"].items()})],
            cardsInfo=[getattr(self, "card", {})], getReviewsOfCards={"32": []})[action]
        return dict(result=result, error=None)

    def test_wrong_profile_and_unsafe_templates(self):
        for key, bad in [("getActiveProfile", "other"), ("modelStyling", {"css":"@import 'remote'"}),
                         ("modelTemplates", {"x":dict(Front="<script></script>", Back="{{Back}}")}),
                         ("modelFieldNames", ["Back","Front"]), ("version", True)]:
            self.overrides = {key:bad}
            with self.assertRaises(Failure):
                self.execute()
            self.assertFalse(self.receipt.exists())
        self.assertEqual(self.actions, [])

    def test_partial_null_is_never_a_retry(self):
        self.overrides["addNotes"] = [None]
        for reconcile in (False, False, True, False):
            with self.assertRaises(Incomplete):
                self.execute(reconcile)
        self.assertEqual(self.actions, ["addNotes"])
        self.assertEqual(json.loads(self.receipt.read_bytes())["pending"], ["addNotes", 0])

    def test_deck_or_id_drift(self):
        self.card["deckName"] = "Elsewhere"
        with self.assertRaises(Incomplete):
            self.execute()
        self.card["deckName"] = DECK
        self.created = [13]
        with self.assertRaises(Incomplete):
            self.execute(True)
        self.created = [12]
        self.assertEqual(self.execute(True)["phase"], "complete")
        self.assertEqual(self.execute()["phase"], "already_complete")
        self.assertEqual(self.actions, ["addNotes"])

    def test_corrupt_receipt_cannot_certify_success(self):
        self.execute()
        saved = json.loads(self.receipt.read_bytes())
        saved["done"] = []
        self.receipt.write_text(json.dumps(saved))
        with self.assertRaises(Incomplete):
            self.execute()

    def test_media_conflict_and_readback(self):
        self.media["fixture.png"] = b"png"
        self.overrides["retrieveMediaFile"] = base64.b64encode(b"different").decode()
        with self.assertRaises(Failure):
            self.execute()
        del self.overrides["retrieveMediaFile"]
        with self.assertRaises(Incomplete):
            self.execute()
        self.assertEqual(self.actions, ["storeMediaFile"])
        self.overrides["retrieveMediaFile"] = base64.b64encode(b"png").decode()
        self.assertEqual(self.execute(True)["phase"], "ready_to_resume")
        self.assertEqual(self.execute()["phase"], "complete")
        self.assertEqual(self.actions, ["storeMediaFile", "addNotes"])

    def test_block_second_token_same_identity(self):
        self.execute()
        self.notes[0]["fields"]["Back"] = "changed"
        self.created = []
        with self.assertRaises(Failure):
            self.execute()
        self.assertEqual(self.actions, ["addNotes"])

    def test_original_history_drift_before_update(self):
        note = self.notes[0]
        note.update(action="update", noteId=12)
        note["before"] = checked.snapshot(self.call, note, 12, "fixture")
        note["before"]["fields"]["Back"] = "old"
        self.overrides["notesInfo"] = [dict(noteId=12, modelName="Basic", cards=[32], tags=note["tags"],
            fields={k:{"value":v} for k,v in note["before"]["fields"].items()})]
        self.overrides["getReviewsOfCards"] = {"32": [{"id": 8}]}
        with self.assertRaises(Failure):
            self.execute()
        self.assertEqual(self.actions, [])

    def test_duplicate_rejection_before_upload(self):
        self.media["fixture.png"] = b"png"
        self.overrides["canAddNotes"] = [False]
        with self.assertRaisesRegex(Failure, "cannot_add"):
            self.execute()
        self.assertFalse(self.receipt.exists())
        self.assertEqual(self.actions, [])

    def test_wrong_ordinal_is_an_uncertain_create(self):
        self.card["ord"] = 1
        with self.assertRaisesRegex(Incomplete, "ordinal_mismatch"):
            self.execute()
        state = checked.receipt(self.receipt)
        self.assertEqual(state["returned"], [12])
        self.assertEqual([e["phase"] for e in state["events"]],
                         ["attempting", "verifying", "uncertain"])
        self.assertEqual(self.actions, ["addNotes"])
