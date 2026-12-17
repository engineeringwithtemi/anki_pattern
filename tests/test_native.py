"""Opt-in tracer. Loopback HTTP double wired only to a new disposable native collection."""
import base64
from http.server import HTTPServer
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from threading import Thread
import unittest
import zlib

from card_creation import rich
from tests.test_cli import Handler, ROOT, DECK
from tests.sync_fixture import JOB, RUNNING, SUCCESS, provider


def diagram():
    """Synthetic scale diagram of three equal widths, with a boundary at each end."""
    def chunk(name, body):
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
    pixels = b"".join(b"\0" + b"".join(
        bytes.fromhex("153047" if x % 90 < 3 or y < 3 or y >= 39
                      else ("91ccef" if x < 90 or x >= 180 else "edcd70"))
        for x in range(273)) for y in range(42))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 273, 42, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


class NativeAPI:
    def __init__(self, col):
        self.col = col
        self.calls = []
        self.writes = []
        self.drop = None
        self.bad = None
        self.failure = None

    def respond(self, request):
        action = request["action"]
        try:
            if request["version"] != 6:
                raise AssertionError("expected v6")
            result = self.act(action, **request["params"])
            if self.drop == action:
                self.drop = None
                return None
            if self.bad == action:
                return dict(result=None, error="provider-private-secret")
            return dict(result=result, error=None)
        except Exception as err:
            self.failure = err
            return dict(result=None, error="fixture-error")

    def act(self, action, **p):
        from google.protobuf.json_format import MessageToDict
        col = self.col
        if action == "version":
            return 6
        if action == "getActiveProfile":
            return "fixture"
        if action == "modelNames":
            return [m.name for m in col.models.all_names_and_ids()]
        if "modelName" in p:
            model = col.models.by_name(p["modelName"])
            if action == "modelFieldNames":
                return [f["name"] for f in model["flds"]]
            if action == "modelStyling":
                return {"css": model["css"]}
            if action == "modelTemplates":
                return {t["name"]: dict(Front=t["qfmt"], Back=t["afmt"]) for t in model["tmpls"]}
        if action == "deckNames":
            return [deck.name for deck in col.decks.all_names_and_ids()]
        if action == "findNotes":
            return list(col.find_notes(p["query"]))
        if action == "notesInfo":
            result = []
            for nid in p["notes"]:
                n = col.get_note(nid)
                result.append(dict(noteId=n.id, profile="fixture", modelName=n.note_type()["name"],
                                   fields={k: dict(value=n[k]) for k in n.keys()}, tags=n.tags,
                                   cards=[c.id for c in n.cards()]))
            return result
        if action == "cardsInfo":
            return [dict(cardId=c.id, note=c.nid, deckName=col.decks.name(c.did), ord=c.ord,
                         modelName=c.note().note_type()["name"], factor=c.factor, interval=c.ivl,
                         queue=c.queue, due=c.due, reps=c.reps, lapses=c.lapses, left=c.left,
                         type=c.type, flags=c.flags) for c in map(col.get_card, p["cards"])]
        if action == "getReviewsOfCards":
            return {str(cid): [MessageToDict(row) for row in col.get_review_logs(cid)]
                    for cid in p["cards"]}
        if action == "retrieveMediaFile":
            path = Path(col.media.dir()) / p["filename"]
            return base64.b64encode(path.read_bytes()).decode() if path.exists() else False
        if action == "canAddNotes":
            return [self.new(n).fields_check() == 0 for n in p["notes"]]
        self.writes.append(action)
        if action == "createDeck":
            return col.decks.id(p["deck"])
        if action == "storeMediaFile":
            return col.media.write_data(p["filename"], base64.b64decode(p["data"]))
        if action == "addNotes":
            notes = [self.new(n) for n in p["notes"]]
            for note in notes:
                col.add_note(note, col.decks.id(DECK))
            return [n.id for n in notes]
        if action == "changeDeck":
            col.set_deck(p["cards"], col.decks.id(p["deck"]))
            return None
        if action == "updateNoteFields":
            n = col.get_note(p["note"]["id"])
            for k, v in p["note"]["fields"].items():
                n[k] = v
            col.update_note(n)
            return None
        raise AssertionError(action)

    def new(self, spec):
        if spec["options"] != dict(allowDuplicate=False) or spec["deckName"] != DECK:
            raise AssertionError("unsafe note")
        n = self.col.new_note(self.col.models.by_name(spec["modelName"]))
        for k, v in spec["fields"].items():
            n[k] = v
        n.tags = spec["tags"]
        return n


@unittest.skipUnless(os.environ.get("ANKI_PATTERN_NATIVE_TEST") == "1", "explicit native fixture only")
class Native(unittest.TestCase):
    def setUp(self):
        from anki.collection import Collection
        old = os.umask(0o077)
        self.addCleanup(os.umask, old)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        if os.environ.get("ANKI_PATTERN_KEEP_EVIDENCE") == "1":
            self.work = Path(tempfile.mkdtemp(prefix="anki-pattern-evidence-"))
            print("Private synthetic evidence", self.work, flush=True)
        self.col = Collection(str(Path(temp.name) / "collection.anki2"))
        self.addCleanup(self.col.close)
        self.api = NativeAPI(self.col)
        http = HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(http.server_close)
        http.respond = self.api.respond
        http.calls = self.api.calls
        Thread(target=http.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(http.shutdown)
        self.port = ("--port", str(http.server_port))
        self.state = self.work / "state"
        self.mcp = provider(self, sse=True)

    def cli(self, *args, ok=True):
        if args[0] == "publish":
            args += ("--sync-port", str(self.mcp.server_port))
        result = subprocess.run([sys.executable, ROOT / "card_creation/intake.py", *args],
                                env=dict(os.environ, ANKI_PATTERN_STATE_DIR=str(self.state),
                                         ANKICONNECT_API_KEY="test-only"),
                                capture_output=True, text=True, timeout=120)
        if self.api.failure:
            raise self.api.failure
        self.assertNotIn("provider-private", result.stdout)
        self.assertNotIn("test-only", result.stdout)
        self.assertEqual(result.returncode, 0 if ok else 1, (result.stdout, result.stderr))
        return json.loads(result.stdout)

    def test_end_to_end(self):
        source = self.work / "lesson.txt"
        source.write_text("Three equal widths on [0,6] give a step size of two.\n"
                          "The area of a rectangle is its width times its height.\n"
                          "A Python function can return width * height.\n")
        job = self.cli("intake", source)["job"]
        image = self.work / "widths.png"
        image.write_bytes(diagram())
        filename = self.cli("media", job, "--file", image)["name"]
        self.assertEqual(filename, rich.png_name(diagram()))
        old = self.col.new_note(self.col.models.by_name("Cloze"))
        self.col.media.write_data("rectangle.png", diagram())
        old.fields = ["A rectangle has {{c1::width}} and {{c2::height}}.",
                      'Old example <img src="rectangle.png">']
        old.tags = ["geometry"]
        self.col.add_note(old, 1)
        ids = sorted(c.id for c in old.cards())
        self.assertEqual(len(ids), 2)
        self.col.sched.set_due_date(ids, "3")
        history = self.api.act("getReviewsOfCards", cards=ids)
        self.assertTrue(all(history.values()))
        original = self.api.act("cardsInfo", cards=ids)
        drafts = [
            dict(id="width", source_refs=["line:1"],
                 front="Split [0, 6] into three equal intervals. What is the horizontal step size?",
                 back=r"\(\Delta x=(6-0)/3=2\)"
                      "<table><tr><th>Interval</th><th>Width</th></tr>"
                      "<tr><td>[0, 2]</td><td>2</td></tr><tr><td>[2, 4]</td><td>2</td></tr>"
                      "<tr><td>[4, 6]</td><td>2</td></tr></table>",
                 image=dict(name=filename, alt="Three equal widths of two from zero to six.")),
            dict(id="area", type="Cloze", action="update", note_id=old.id, source_refs=["line:2"],
                 front="Rectangle area equals {{c1::width}} times {{c2::height}}.",
                 image=dict(name=filename, original="rectangle.png",
                            alt="A rectangle divided into three equal strips."),
                 back=r"\(A=w h\), where \(w\) is width and \(h\) is height."),
            dict(id="python", source_refs=["line:3"],
                 front="How can a Python function return the area of a rectangle?",
                 code=dict(language="Python", text="def area(width, height):\n    return width * height\n")),
            dict(id="intervals", source_refs=["line:1"], type="Cloze",
                 front="A span of 6 split into {{c1::three}} equal steps has width {{c2::two}} per step."),
            dict(id="omitted", front="Not selected", source_refs=["line:1"])]
        selected = [d["id"] for d in drafts[:-1]]
        self.cli("drafts", job, json.dumps(drafts))
        for i in range(1, 4):
            self.cli("coverage", job, "line:"+str(i), "covered")
        target = (*self.port, "--profile", "fixture", "--select", *selected)
        self.assertFalse(self.cli("preflight", job, *target)["stagingExists"])
        info = self.cli("preview", job, *target)
        self.assertEqual((info["cards"], info["screenshots"]), (6, 48))
        token = info["token"]
        preview = Path(info["directory"])
        plan = json.loads((preview / "plan.json").read_bytes())
        self.assertEqual(plan["notes"][1]["before"]["history"], history)
        self.assertTrue(plan["notes"][1]["diff"]["Text"])
        self.assertEqual(plan["notes"][2]["greg"]["version"], "26.11.0")
        self.assertEqual(len(plan["media"]), 3)
        self.assertEqual(plan["notes"][1]["originalMedia"], ["rectangle.png"])
        self.assertTrue(any(row["math"] for row in plan["report"]["results"]))
        self.assertTrue(any(row["images"] and row["cells"] for row in plan["report"]["results"]))
        evidence = self.work / "review.json"
        evidence.write_text('{"reviewed":true}')
        self.cli("review", job, token, "--file", evidence, ok=False)
        # Synthetic inputs to exercise the evidence schema. No assertion of a human review.
        evidence.write_text(json.dumps(dict(token=token, reviewer="fixture-only", observations={
            i: dict(source="synthetic example", visual="schema test only", overlap="fixture only")
            for i in selected})))
        review = self.cli("review", job, token, "--file", evidence)
        self.assertEqual(self.cli("review", job, token, "--file", evidence), review)
        self.assertEqual(self.cli("publish", job, token, *self.port, "--authorize", "wrong",
                                  "--authorize-updates", ok=False)["error"], "review_authorization_mismatch")
        publish = ("publish", job, token, *self.port, "--authorize", review["authorizationDigest"])
        self.cli(*publish, ok=False)
        publish += ("--authorize-updates",)
        manifest_path = Path(job) / "manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        original_manifest = manifest_path.read_bytes()
        manifest["sections"][0]["text"] = "Edited source"
        manifest_path.write_text(json.dumps(manifest))
        self.assertEqual(self.cli(*publish, ok=False)["error"], "stale_preview")
        manifest_path.write_bytes(original_manifest)
        shot = preview / plan["report"]["results"][0]["filename"]
        data = shot.read_bytes()
        shot.write_bytes(b"stale")
        self.assertEqual(self.cli(*publish, ok=False)["error"], "changed_render")
        shot.write_bytes(data)
        self.cli("drafts", job, json.dumps([dict(drafts[0], back="changed")]))
        self.assertEqual(self.cli(*publish, ok=False)["error"], "stale_preview")
        self.cli("drafts", job, json.dumps([drafts[0]]))
        (Path(job) / filename).write_bytes(diagram() + b"x")
        self.cli(*publish, ok=False)
        (Path(job) / filename).write_bytes(diagram())
        self.assertEqual(self.api.writes, [])
        self.api.bad = "canAddNotes"
        self.api.drop = "addNotes"
        self.assertEqual(self.cli(*publish, ok=False)["error"], "api_error")
        self.assertEqual(self.api.writes, ["createDeck"])
        self.api.bad = None
        self.assertEqual(self.cli(*publish, ok=False)["error"], "reconciliation_needed")
        self.assertEqual(self.cli("reconcile", job, token, *self.port)["phase"], "ready_to_resume")
        lost = self.cli(*publish, ok=False)
        self.assertTrue(lost["reconciliationNeeded"])
        receipt = self.state / "checked-receipts" / (token + ".json")
        self.assertEqual(json.loads(receipt.read_bytes())["pending"], ["addNotes", 0])
        before = list(self.api.writes)
        self.cli(*publish, ok=False)
        recovered = self.cli("reconcile", job, token, *self.port)
        self.assertEqual(recovered["phase"], "ready_to_resume")
        self.assertEqual(before, self.api.writes)
        self.api.drop = "updateNoteFields"
        self.assertTrue(self.cli(*publish, ok=False)["reconciliationNeeded"])
        self.cli("reconcile", job, token, *self.port)
        self.assertEqual(self.mcp.requests, [])
        self.mcp.replies = [RUNNING, None, RUNNING, dict(SUCCESS, result=dict(
            outcome="NORMAL_SYNC", media_error=None))]
        pending = self.cli(*publish, ok=False)
        self.assertTrue(pending["publicationVerified"])
        self.assertFalse(pending["sync"]["confirmed"])
        self.assertEqual(pending["sync"]["job_id"], JOB)
        self.assertEqual(json.loads(receipt.read_bytes())["sync"], pending["sync"])
        writes = self.api.writes.copy()
        check = self.cli("reconcile", job, token, *self.port, ok=False)
        self.assertEqual(check["phase"], "sync_pending")
        self.assertEqual(self.mcp.calls, [{}, {"job_id": JOB}])
        result = self.cli(*publish)
        self.assertNotIn("provider-private", receipt.read_text())
        self.assertTrue(result["sync"]["confirmed"])
        self.assertFalse(result["phoneVerified"])
        self.assertEqual(pending["noteIds"], result["noteIds"])
        self.assertEqual(writes, self.api.writes)
        self.assertEqual(result["phase"], "complete")
        self.assertEqual(len(result["noteIds"]), 4)
        self.assertEqual(len(set(result["cardIds"])), 6)
        self.assertEqual(result["noteIds"][1], old.id)
        self.assertEqual(sorted(self.col.find_cards("nid:"+str(old.id))), ids)
        self.assertEqual(self.api.act("getReviewsOfCards", cards=ids), history)
        self.assertEqual(self.api.act("cardsInfo", cards=ids),
                         [dict(card, deckName=DECK) for card in original])
        self.assertEqual(self.col.get_note(old.id).tags, ["geometry"])
        self.assertIn('src="rectangle.png"', self.col.get_note(old.id)["Back Extra"])
        self.assertEqual((Path(self.col.media.dir()) / "rectangle.png").read_bytes(), diagram())
        self.assertEqual(len(self.col.find_notes("")), 4)
        self.assertEqual(self.cli(*publish)["phase"], "already_complete")
        self.assertEqual(self.cli("reconcile", job, token, *self.port)["phase"], "verified_complete")
        self.assertEqual(self.api.writes, ["createDeck", "storeMediaFile", "storeMediaFile",
                                          "addNotes", "changeDeck", "updateNoteFields",
                                          "addNotes", "addNotes"])
        self.assertEqual(self.mcp.calls, [{}] + [{"job_id": JOB}] * 3)
        self.assertNotIn("test-only", str(self.mcp.requests))
        for path in self.state.rglob("*"):
            self.assertEqual(path.stat().st_mode & 0o777, 0o700 if path.is_dir() else 0o600)
        (self.work / "trace.json").write_text(json.dumps(dict(result=result, writes=self.api.writes,
            nativeHistory=history, kind="disposable native Anki via HTTP double, fixture MCP",
            syncCalls=self.mcp.calls, preview=info), indent=2))

    def test_offline_render_gates(self):
        source = self.work / "source.txt"
        source.write_text("Untrusted input <script>alert('ignored')</script>")
        job = self.cli("intake", source)["job"]
        draft = dict(id="a", front="Question?", source_refs=["line:1"])
        def preview(d, ok):
            self.cli("drafts", job, json.dumps([d]))
            return self.cli("preview", job, "--select", "a", ok=ok)
        bad = preview(dict(draft, back=r"\(\frac{1}\)"), False)
        self.assertIn("math_error", bad["error"])
        too_wide = preview(dict(draft, back=r"\(" + "w"*60 + r"\)"), False)
        self.assertIn("overflow", too_wide["error"])
        code = 'def literal():\n    return "<script>"'
        info = preview(dict(draft, code={"text":code, "language":"Python", "side":"front"},
                            back="Return a literal string."), True)
        self.assertFalse(info["targetChecked"])
        empty = self.work / "coverage-check.json"
        empty.write_text("{}")
        self.assertEqual(self.cli("review", job, info["token"], "--file", empty, ok=False)["error"],
                         "coverage_incomplete")
        front = (Path(info["directory"]) / "0-0-front.html").read_text()
        self.assertNotIn("<script>", front)
        self.assertNotIn("alert", front)
        self.assertIn("&lt;script&gt;", front)
        self.assertEqual(self.api.calls, [])
        self.assertEqual(self.mcp.requests, [])
        plan = json.loads((Path(info["directory"]) / "plan.json").read_bytes())
        from card_creation import render
        from card_creation.anki_publish import Failure
        plan["report"]["results"].pop()
        with self.assertRaisesRegex(Failure, "missing_render"):
            render.validate_report(Path(info["directory"]), plan)
        self.cli("publish", job, info["token"], "--authorize", "x", *self.port, ok=False)
        self.assertEqual(self.api.calls, [])
        self.assertEqual(self.mcp.requests, [])
