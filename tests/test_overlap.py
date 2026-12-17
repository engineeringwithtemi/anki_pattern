"""Private, synthetic jobs and a fake AnkiConnect v6 transport."""
import json
from pathlib import Path
from unittest.mock import patch

from tests.test_sources import FIX, Offline


def note(nid):
    return {"noteId": nid, "modelName": "Basic", "fields": {
        "Front": {"value": "<b>Final</b> value?", "order": 0},
        "Back": {"value": "Net change", "order": 1},
        "Purpose": {"value": "Check units", "order": 2}}}


class Inventory(Offline):
    def setUp(self):
        super().setUp()
        src = self.root / "source.txt"
        src.write_text("Unrelated words Rome")
        self.job = self.cli("intake", src)["job"]
        self.cli("drafts", self.job, json.dumps([{"front": "Initial quantity?",
                  "back": "Net change", "source_refs": ["line:1"]}]))

    def test_against_drafts_and_exports(self):
        other = self.cli("intake", FIX / "lesson.srt")["job"]
        self.cli("drafts", other, "--file", FIX / "batch.json")
        argv = ("overlap", other, "--export", FIX / "notes.json")
        first = self.cli(*argv)
        self.assertEqual(first, self.cli(*argv))
        self.assertIn("unresolved", first["notice"])
        inventory = first["candidates"]
        self.assertEqual(len(inventory), 5)
        self.assertEqual(inventory["note:101"]["front"], "How do you calculate final quantity?")
        self.assertIn("initial", inventory["note:101"]["back"])
        self.assertIn("rate", inventory["note:101"]["purpose"])
        self.assertIn("note:other", inventory)
        self.assertEqual(len(first["targets"]), 2)
        for target in first["targets"]:
            matches = [m for m in first["matches"] if m["target"] == target]
            ids = {m["candidate"] for m in matches}
            self.assertNotIn(target, ids)
            self.assertIn("note:101", ids)
            self.assertNotIn("note:other", ids)
            self.assertTrue(any(Path(self.job).name in i for i in ids))
            self.assertTrue(any(Path(other).name in i for i in ids))
        self.assertTrue(any("purpose" in m["evidence"] for m in first["matches"]))
        self.assertTrue(any("back" in m["evidence"] for m in first["matches"]))
        report = self.cli("overlap", self.job, "--export", FIX / "notes.json")
        self.assertNotIn("note:other", {m["candidate"] for m in report["matches"]})

    def test_pending_unimported_batch_and_legacy(self):
        job = self.cli("intake", FIX / "lesson.vtt")["job"]
        args = ("overlap", job, "--batch", FIX / "batch.json")
        before = self.cli(*args)
        self.assertEqual(len(before["targets"]), 2)
        self.assertEqual(self.cli("show", job)["drafts"], [])
        self.cli("drafts", job, "--file", FIX / "batch.json")
        self.assertEqual(before, self.cli(*args))
        self.fails("overlap", self.job, "--batch", FIX / "batch.json")
        legacy = self.root / "legacy.txt"
        legacy.write_text("initial quantity\n")
        self.assertTrue(any(m.get("text") == "initial quantity" for m in
                            self.cli("overlap", self.job, legacy)["matches"]))

    def test_no_match_is_unresolved_and_corruption_is_not_ignored(self):
        report = self.cli("overlap", self.job)
        self.assertEqual(report["matches"], [])
        self.assertIn("unresolved", report["notice"])
        self.assertFalse(report["collection_checked"])
        other = self.cli("intake", FIX / "lesson.srt")["job"]
        (Path(other) / "manifest.json").write_text("{}")
        self.fails("overlap", self.job)

    def test_bad_export_and_invalid_purpose(self):
        src = self.root / "bad.json"
        for bad in (None, [{}], [{"id": "x", "front": "  "}], [dict(id=1, front="x")] * 2):
            src.write_text(json.dumps(bad))
            self.fails("overlap", self.job, "--export", src)
        self.fails("drafts", self.job, '[{"front":"x","purpose":4,"source_refs":["line:1"]}]')

    def rpc(self, *replies):
        conn = self.enterContext(patch("http.client.HTTPConnection")).return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.side_effect = [json.dumps(r if isinstance(r, dict) else
                                    dict(error=None, result=r)).encode() for r in replies]
        return conn.request

    def test_scoped_protocol(self):
        request = self.rpc([45, 42], [note(42), note(45)])
        query = '"deck:AI Staging" quantity'
        result = self.cli("overlap", self.job, "--query", query)
        self.assertTrue(result["collection_checked"])
        self.assertEqual([json.loads(call.args[2])["action"] for call in request.call_args_list],
                         ["findNotes", "notesInfo"])
        first, second = [json.loads(call.args[2]) for call in request.call_args_list]
        self.assertEqual(first["version"], 6)
        self.assertEqual(first["params"], {"query": query})
        self.assertCountEqual(second["params"]["notes"], [45, 42])
        self.assertEqual({m["candidate"] for m in result["matches"]}, {"note:42", "note:45"})
        self.assertEqual(result["candidates"]["note:42"]["purpose"], "Check units")

    def test_scope_and_protocol_errors(self):
        req = self.rpc()
        for query in ["", "  ", "*", "deck:*", '""', "re:.+", "-tag:abc", "deck:", "_"]:
            self.fails("overlap", self.job, "--query=" + query)
        req.assert_not_called()
        for replies in [([True],), ([1, 1],), (list(range(1, 502)),),
                        ([42], []), ([42], [note(5)]), ([42], [None]),
                        ([42], [dict(note(42), fields={})]),
                        (dict(result=None, error="PRIVATE"),)]:
            req = self.rpc(*replies)
            self.assertNotIn("PRIVATE", self.fails("overlap", self.job, "--query", "abc"))
            self.assertLessEqual(req.call_count, len(replies))

    def test_empty_and_batched_read(self):
        request = self.rpc([])
        report = self.cli("overlap", self.job, "--query", "quantity")
        self.assertEqual(report["matches"], [])
        self.assertIn("unresolved", report["notice"])
        request.assert_called_once()
        ids = list(range(1, 102))
        request = self.rpc(ids, list(map(note, ids[:100])), [note(101)])
        report = self.cli("overlap", self.job, "--query", "quantity", "--port", "8888")
        self.assertEqual(request.call_count, 3)
        self.assertEqual(len(report["matches"]), 101)

    def test_read_only_guard(self):
        from card_creation import inventory
        req = self.rpc()
        with self.assertRaises(ValueError):
            inventory.anki_read(8765, "findNotes", {"query": "*"})
        for action in ("addNotes", "sync", "multi", "deleteNotes"):
            with self.assertRaises(ValueError):
                inventory.anki_read(8765, action, {})
        req.assert_not_called()
