"""Receipts and fail-closed recovery using real loopback HTTP and explicit test doubles."""
import base64
from http.server import HTTPServer
import json
from pathlib import Path
import tempfile
import time
from threading import Thread
import unittest
from unittest.mock import patch

from card_creation import checked, rich
from card_creation.anki_publish import connect, DECK, Failure, Incomplete
from tests.test_cli import Handler
from tests.test_rich import draft
from tests.sync_fixture import JOB, RUNNING, SUCCESS, provider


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
        self.mcp = provider(self)

    def plan(self):
        return dict(notes=self.notes, target=self.target,
                    media={n: rich.sha(v) for n, v in self.media.items()})

    def execute(self, reconcile=False):
        plan = self.plan()
        token = rich.fingerprint(plan)
        self.receipt = self.path / (token + ".json")
        return checked.execute(self.call, self.path, token, plan, self.media, {}, reconcile=reconcile,
                               sync_port=self.mcp.server_port)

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
        self.assertEqual(self.execute(True)["phase"], "sync_pending")
        self.assertEqual(self.mcp.requests, [])
        self.assertEqual(self.execute()["phase"], "complete")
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

    def test_publish_intent_job_then_terminal_confirmation(self):
        snapshots = []
        self.mcp.inspect = lambda args: snapshots.append(checked.receipt(self.receipt))
        self.mcp.replies = [RUNNING, RUNNING, SUCCESS]
        result = self.execute()
        self.assertEqual(result["phase"], "complete")
        self.assertTrue(result["publicationVerified"])
        self.assertFalse(result["phoneVerified"])
        self.assertEqual(result["sync"]["result"], SUCCESS["result"])
        self.assertEqual(result["sync"]["phase"], "done")
        self.assertTrue(result["sync"]["confirmed"])
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}, {"job_id": JOB}])
        self.assertEqual(snapshots[0]["done"], [dict(noteId=12, cardIds=[32])])
        self.assertTrue(snapshots[0]["publicationVerified"])
        self.assertTrue(snapshots[0]["sync"]["requested"])
        self.assertIsNone(snapshots[0]["sync"]["job_id"])
        self.assertEqual(snapshots[1]["sync"]["job_id"], JOB)
        self.assertFalse(snapshots[2]["sync"]["confirmed"])
        self.assertEqual(checked.receipt(self.receipt)["sync"], result["sync"])
        self.assertEqual(self.execute()["phase"], "already_complete")
        self.assertEqual(len(self.mcp.calls), 3)
        self.assertEqual([r["method"] for _, _, r in self.mcp.requests],
                         ["initialize", "notifications/initialized"] + ["tools/call"] * 3)
        for path, headers, req in self.mcp.requests:
            self.assertEqual(path, "/")
            self.assertEqual(req["jsonrpc"], "2.0")
            self.assertIn("application/json", headers["Accept"])
            self.assertIn("text/event-stream", headers["Accept"])
            if req["method"] == "tools/call":
                self.assertEqual(req["params"]["name"], "sync")

    def test_lost_start_never_reissued(self):
        self.mcp.replies = [None]
        for reconcile in (False, True, False):
            result = self.execute(reconcile)
            self.assertFalse(result["ok"])
            self.assertEqual(result["noteIds"], [12])
            self.assertFalse(result["sync"]["confirmed"])
            self.assertIsNone(result["sync"]["job_id"])
        self.assertEqual(self.mcp.calls, [{}])
        self.assertEqual(self.actions, ["addNotes"])

    def test_invalid_start_no_id_blocks_replay(self):
        self.mcp.replies = [dict(status="running")]
        for _ in range(2):
            self.assertFalse(self.execute()["ok"])
        self.assertEqual(self.mcp.calls, [{}])

    def test_pending_job_reuses_id_across_transport_and_profile_errors(self):
        self.mcp.replies = [RUNNING, None, SUCCESS]
        result = self.execute()
        self.assertFalse(result["ok"])
        self.assertEqual(result["sync"]["job_id"], JOB)
        self.overrides["getActiveProfile"] = "other"
        self.assertFalse(self.execute()["ok"])
        self.assertEqual(len(self.mcp.calls), 2)
        self.overrides.clear()
        self.assertEqual(self.execute()["phase"], "complete")
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}, {"job_id": JOB}])
        self.assertEqual(self.actions, ["addNotes"])

    def test_replay_cannot_switch_sync_target(self):
        self.mcp.replies = [RUNNING, None]
        self.assertFalse(self.execute()["ok"])
        self.mcp = provider(self)
        with self.assertRaisesRegex(Failure, "target_changed"):
            self.execute()
        self.assertEqual(self.mcp.requests, [])

    def test_running_timeout_then_resume_text_sse(self):
        self.mcp.sse = self.mcp.text_only = True
        self.mcp.replies = [RUNNING, RUNNING, dict(SUCCESS, result=dict(
            outcome="NORMAL_SYNC", media_error=None))]
        with patch("card_creation.anki_sync.MAX_POLLS", 1):
            pending = self.execute()
        self.assertFalse(pending["ok"])
        self.assertEqual(pending["error"], "sync_timeout")
        self.assertEqual(pending["sync"]["status"], "running")
        self.assertEqual(self.execute()["sync"]["result"]["outcome"], "NORMAL_SYNC")
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}, {"job_id": JOB}])

    def test_terminal_errors_and_malformed_polls_never_confirm(self):
        secret = "provider-private-secret"
        cases = [
            (401, "sync_auth_error"),
            (dict(RUNNING, status="error", error="authentication failed " + secret), "sync_auth_error"),
            (dict(RUNNING, status="error", error=secret), "sync_error"),
            (dict(RUNNING, status="conflict", legal_directions=["upload"]), "sync_conflict"),
            (dict(RUNNING, status="cancelled"), "sync_cancelled"),
            (dict(isError=True, content=[dict(type="text", text="not_found " + secret)]),
             "sync_job_not_found"),
            (dict(SUCCESS, job_id="different"), "sync_invalid_response"),
            (dict(SUCCESS, status="unknown"), "sync_invalid_response"),
            (dict(SUCCESS, phase="media"), "sync_unconfirmed"),
            (dict(SUCCESS, error=secret), "sync_error"),
            (dict(SUCCESS, media_error=secret), "sync_media_error"),
            (dict(SUCCESS, required="FULL_SYNC"), "sync_conflict"),
            (dict(SUCCESS, result=dict(outcome="FULL_SYNC", media_error=None)), "sync_unconfirmed"),
            (dict(SUCCESS, result=dict(outcome="NO_CHANGES")), "sync_unconfirmed"),
            (dict(SUCCESS, result=dict(outcome="NORMAL_SYNC", media_error=secret)), "sync_media_error"),
            (dict(SUCCESS, result=None), "sync_unconfirmed"),
            (dict(SUCCESS, legal_directions=""), "sync_unconfirmed"),
            ({k: v for k, v in SUCCESS.items() if k != "required"}, "sync_unconfirmed"),
        ]
        self.mcp.replies = [RUNNING] + [row for row, _ in cases]
        for _, error in cases:
            with self.subTest(error=error):
                result = self.execute()
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], error)
                self.assertEqual(result["sync"]["error"], error)
                self.assertFalse(result["sync"]["confirmed"])
                self.assertEqual(result["sync"]["job_id"], JOB)
                self.assertNotIn(secret, self.receipt.read_text() + json.dumps(result))
        self.assertEqual(self.mcp.calls, [{}] + [{"job_id": JOB}] * len(cases))
        self.assertEqual(self.actions, ["addNotes"])

    def test_old_publication_only_receipt_requires_sync(self):
        self.target.pop("port")  # Pre-upgrade target shape.
        plan = self.plan()
        token = rich.fingerprint(plan)
        old = dict(token=token, plan=plan, review={}, pending=None, returned=None,
                   done=[dict(noteId=12, cardIds=[32])])
        self.created = [12]
        checked.checkpoint(self.path / (token + ".json"), old, "complete")
        check = self.execute(True)
        self.assertFalse(check["ok"])
        self.assertEqual(check["phase"], "sync_pending")
        self.assertEqual(self.mcp.requests, [])
        result = self.execute()
        self.assertEqual(result["phase"], "complete")
        self.assertEqual(result["noteIds"], [12])
        self.assertEqual(result["cardIds"], [32])
        self.assertTrue(result["sync"]["confirmed"])
        self.assertEqual(self.actions, [])
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}])

    def test_start_socket_timeout_is_ambiguous(self):
        self.mcp.inspect = lambda args: time.sleep(0.2)
        self.mcp.replies = [None]
        with patch("card_creation.anki_sync.TIMEOUT", 0.05):
            result = self.execute()
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "sync_timeout")
        self.assertTrue(result["reconciliationNeeded"])
        self.assertEqual(self.execute()["error"], "sync_start_uncertain")
        self.assertEqual(self.mcp.calls, [{}])

    def test_interruption_after_intent_and_before_reply(self):
        from card_creation.anki_sync import SyncClient
        with patch.object(SyncClient, "sync", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.execute()
        self.assertEqual(checked.receipt(self.receipt)["phase"], "sync_requested")
        self.assertEqual(self.execute()["error"], "sync_start_uncertain")
        self.assertEqual(self.mcp.calls, [])
        self.assertEqual(self.actions, ["addNotes"])

    def test_interrupt_after_started_resumes_known_job(self):
        original = checked.checkpoint
        def interrupt(path, state, phase, **changes):
            original(path, state, phase, **changes)
            if phase == "sync_started":
                raise KeyboardInterrupt
        with patch.object(checked, "checkpoint", interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.execute()
        self.assertEqual(checked.receipt(self.receipt)["sync"]["job_id"], JOB)
        self.assertEqual(self.execute()["phase"], "complete")
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}])
        self.assertEqual(self.actions, ["addNotes"])

    def test_malformed_start_with_id_can_only_poll_that_job(self):
        self.mcp.replies = [dict(job_id=JOB), SUCCESS]
        self.assertEqual(self.execute()["error"], "sync_invalid_response")
        self.assertEqual(self.execute()["phase"], "complete")
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}])

    def test_invalid_port_and_target_drift_block_before_writes(self):
        with self.assertRaisesRegex(Failure, "invalid_sync_port"):
            checked.execute(self.call, self.path, rich.fingerprint(self.plan()), self.plan(),
                            self.media, {}, sync_port=0)
        self.target["port"] += 1
        with self.assertRaisesRegex(Failure, "target_changed"):
            self.execute()
        self.assertEqual(self.mcp.requests, [])
        self.assertEqual(self.actions, [])

    def test_completed_receipt_requires_confirmed_result(self):
        self.execute()
        state = checked.receipt(self.receipt)
        state["sync"]["result"].pop("media_error")
        checked.checkpoint(self.receipt, state, "complete")
        with self.assertRaisesRegex(Incomplete, "invalid_receipt"):
            self.execute()
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}])

    def test_partial_publication_never_starts_sync(self):
        self.overrides["addNotes"] = None
        with self.assertRaises(Incomplete):
            self.execute()
        self.assertEqual(self.mcp.requests, [])

    def test_mismatched_rpc_id_is_an_uncertain_start(self):
        self.mcp.envelope = lambda reply: dict(reply, id=reply["id"] + 1)
        self.assertEqual(self.execute()["error"], "sync_invalid_response")
        self.assertEqual(self.execute()["error"], "sync_start_uncertain")
        self.assertEqual(self.mcp.calls, [{}])

    def test_json_rpc_error_and_null_ack_cannot_confirm(self):
        self.mcp.replies = [RUNNING, None, SUCCESS, SUCCESS]
        self.assertFalse(self.execute()["ok"])
        self.mcp.envelope = lambda reply: dict(jsonrpc="2.0", id=reply["id"], error=dict(
            code=-1, message="job expired provider-private-secret"))
        self.assertEqual(self.execute()["error"], "sync_job_not_found")
        self.assertNotIn("provider-private", self.receipt.read_text())
        self.mcp.envelope = lambda reply: dict(reply, result=None)
        self.assertEqual(self.execute()["error"], "sync_invalid_response")
        self.assertEqual(self.mcp.calls, [{}] + [{"job_id": JOB}] * 3)

    def test_switch_profile_before_confirmation(self):
        def switch(args):
            if args:
                self.overrides["getActiveProfile"] = "another"
        self.mcp.inspect = switch
        result = self.execute()
        self.assertFalse(result["ok"])
        self.assertFalse(result["sync"]["confirmed"])
        self.assertEqual(result["error"], "wrong_profile")
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}])
