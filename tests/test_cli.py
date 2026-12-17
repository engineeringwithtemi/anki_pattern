import fcntl
import json
import os
from pathlib import Path
import shutil
from types import SimpleNamespace
import subprocess
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
DECK = "AI Staging"
CARD = dict(type="Basic", front="Private question", back=r"\(x &lt; 3\)", tags=["one", "two"])
BATCH = dict(deckName=DECK, cards=[CARD, dict(CARD, front="Other question")])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append(request)
        reply = self.server.respond(request)
        if reply is None:  # Accepted request, lost response.
            self.close_connection = True
            return
        body = reply if isinstance(reply, bytes) else json.dumps(reply).encode()
        self.send_response(getattr(self.server, 'status', 200))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class PipeHandler(Handler):
    """HTTP over private subprocess pipes when the sandbox denies sockets."""
    protocol_version = "HTTP/1.1"

    def setup(self):
        self.rfile, self.wfile = self.request


class CLI(unittest.TestCase):
    def setUp(self):
        # Never execute the legacy curl script, even when testing the base tree.
        source = ROOT / "card_creation"
        self.assertNotIn("curl", (source / "add_anki_cards.sh").read_text(),
                         "unsafe legacy wrapper still present")
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.script = self.work / "card_creation" / "add_anki_cards.sh"
        shutil.copytree(source, self.script.parent)
        self.path = self.work / "input.json"
        self.path.write_text(json.dumps(BATCH))
        self.env = dict(os.environ, ANKICONNECT_API_KEY="private-test-key")
        try:
            self.http = HTTPServer(("127.0.0.1", 0), Handler)
            self.addCleanup(self.http.server_close)
            Thread(target=self.http.serve_forever, args=(0.01,), daemon=True).start()
            self.addCleanup(self.http.shutdown)
        except PermissionError:
            self.http = SimpleNamespace(server_port=12345)
            self.env["PYTHONPATH"] = str(self.work)
            (self.work / "sitecustomize.py").write_text("""
import os, socket
class Pipe:
    def sendall(self, data):
        os.write(int(os.environ["REQUEST_FD"]), data)
    def makefile(self, mode):
        return os.fdopen(os.dup(int(os.environ["RESPONSE_FD"])), mode)
    def setsockopt(self, *args): pass
    def close(self): pass
def connect(address, timeout, source=None):
    assert address == ("127.0.0.1", 12345) and 0 < timeout <= 8
    return Pipe()
socket.create_connection = connect
""")
        self.http.calls = []
        self.http.respond = lambda req: None

    def cli(self, *args, ok=False):
        fds = ()
        if isinstance(self.http, SimpleNamespace):
            reader, request = os.pipe()
            response, writer = os.pipe()
            fds = (request, response)
            self.env.update(REQUEST_FD=str(request), RESPONSE_FD=str(response))
            streams = (os.fdopen(reader, "rb"), os.fdopen(writer, "wb"))
            thread = Thread(target=PipeHandler, args=(streams, None, self.http), daemon=True)
            thread.start()
        try:
            p = subprocess.run([self.script, "--port", str(self.http.server_port), *args],
                               cwd=self.work, timeout=10, capture_output=True, text=True,
                               env=self.env, pass_fds=fds)
        finally:
            for fd in fds:
                os.close(fd)
            if fds:
                thread.join()
        self.assertEqual(p.stderr, "")
        self.assertNotIn("private-test-key", p.stdout)
        self.assertNotIn("provider-secret", p.stdout)
        self.assertNotIn("Private question", p.stdout)
        result = json.loads(p.stdout)
        self.assertIs(result["ok"], ok, result)
        self.assertEqual(p.returncode == 0, ok, result)
        return result

    def test_offline(self):
        result = self.cli(self.path, ok=True)
        self.assertEqual((result["phase"], result["count"]), ("preview", 2))
        self.cli()
        self.cli(self.path, "--pub")
        self.cli(self.path, "--key", "private-test-key")
        self.cli(self.path, "--port", "99999")
        self.assertEqual(self.http.calls, [])

    def test_bad_input(self):
        for raw in ["{", "null", '{"action":"addNotes"}', '{"cards":[],"cards":[]}']:
            self.path.write_text(raw)
            self.cli(self.path, "--publish")
        for batch in [dict(BATCH, deckName="Maths"), dict(BATCH, cards=[]),
                      dict(BATCH, action="addNotes"), dict(BATCH, cards=[CARD, CARD])]:
            self.path.write_text(json.dumps(batch))
            self.cli(self.path, "--publish")
        for change in [dict(type="Cloze"), dict(fields={}), dict(tags="tag"),
                       dict(tags=["two words"]), dict(tags=[1]), dict(front=4),
                       dict(back="<b>  </b>"), dict(front=" "), dict(front="[sound:q.mp3]"),
                       dict(back='<img src="a.png">'), dict(back="<b>oops</i>"),
                       dict(back=r"\(0 < x < 3\)"), dict(back="x > y"),
                       dict(back=r"\(x &amp;lt; y\)"), dict(front=r"\(x\]")]:
            with self.subTest(change=change):
                self.path.write_text(json.dumps(dict(BATCH, cards=[dict(CARD, **change)])))
                self.cli(self.path, "--publish")
        self.assertEqual(self.http.calls, [])

    @property
    def actions(self):
        return [req["action"] for req in self.http.calls]

    def receipt(self):
        paths = list((self.work / ".anki-private/receipts").glob("*.json"))
        self.assertEqual(len(paths), 1)
        path = paths[0]
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        raw = path.read_text()
        for secret in ("private-test-key", "provider-secret", "Private question", "Other question"):
            self.assertNotIn(secret, raw)
        data = json.loads(raw)
        self.assertEqual(data["sha256"], path.stem)
        return data

    def server(self, missing=False, overrides=None):
        self.before = {}
        notes = [dict(noteId=i, modelName="Basic", tags=["two", "one"], cards=[i+100],
                      fields={"Front": {"value": card["front"]}, "Back": {"value": card["back"]}})
                 for i, card in enumerate(BATCH["cards"], 11)]
        self.results = dict(version=6, modelNames=["Basic"], modelFieldNames=["Front", "Back"],
                            modelTemplates={"Card 1": {"Front": "{{Front}}", "Back": "{{Back}}"}},
                            deckNames=[] if missing else [DECK], createDeck=77,
                            canAddNotes=[True, True], addNotes=[11, 12], notesInfo=notes,
                            cardsInfo=[dict(cardId=i+100, note=i, deckName=DECK) for i in (11, 12)])

        def respond(req):
            action = req["action"]
            if action in ("createDeck", "addNotes"):
                self.before[action] = [p.read_text() for p in
                                       (self.work / ".anki-private/receipts").glob("*.json")]
            if overrides and action in overrides:
                return overrides[action]
            if action == "createDeck":
                self.results["deckNames"] = [DECK]
            return {"result": self.results.get(action), "error": None}

        self.http.respond = respond

    def test_publish(self):
        self.server(missing=True)
        result = self.cli(self.path, "--publish", ok=True)
        self.assertEqual(self.actions, ["version", "modelNames", "modelFieldNames",
                                       "modelTemplates", "deckNames", "createDeck", "deckNames",
                                       "canAddNotes", "addNotes", "notesInfo", "cardsInfo"])
        for call in self.http.calls:
            self.assertEqual(call["version"], 6)
            self.assertEqual(call["key"], "private-test-key")
        params = {r["action"]: r["params"] for r in self.http.calls}
        self.assertEqual(params["createDeck"], {"deck": DECK})
        self.assertEqual(params["modelFieldNames"], {"modelName": "Basic"})
        self.assertEqual(params["canAddNotes"], params["addNotes"])
        for note, card in zip(params["addNotes"]["notes"], BATCH["cards"]):
            self.assertEqual(note, dict(deckName=DECK, modelName="Basic",
                                        fields=dict(Front=card["front"], Back=card["back"]),
                                        tags=card["tags"], options=dict(allowDuplicate=False)))
        self.assertEqual(params["notesInfo"], {"notes": [11, 12]})
        self.assertEqual(params["cardsInfo"], {"cards": [111, 112]})
        for action in ("createDeck", "addNotes"):
            attempt = json.loads(self.before[action][0])
            self.assertEqual(attempt["phase"], action)
            self.assertEqual(attempt["sha256"], result["sha256"])
        self.assertEqual(self.receipt()["phase"], "complete")
        self.assertTrue(result["publicationOnly"])
        self.assertFalse(result["syncVerified"])
        self.assertEqual(result["noteIds"], [11, 12])
        self.assertEqual(result["cardIds"], [111, 112])
        self.path.write_text(json.dumps(BATCH, sort_keys=True, indent=2))
        replay = self.cli(self.path, "--publish", ok=True)
        self.assertEqual(replay["noteIds"], [11, 12])
        self.assertEqual(self.actions.count("addNotes"), 1)

    def test_preflight(self):
        for action, value in [("version", 5), ("modelNames", ["Other"]),
                              ("modelFieldNames", ["Front", "Extra"]), ("modelTemplates", {}),
                              ("deckNames", None), ("canAddNotes", [True, False]),
                              ("canAddNotes", [True]), ("canAddNotes", [1, True])]:
            with self.subTest(action=action):
                self.server()
                self.results[action] = value
                self.cli(self.path, "--publish")
                self.assertEqual(self.actions[-1], action)
        self.assertNotIn("addNotes", self.actions)
        self.assertNotIn("createDeck", self.actions)

    def test_provider_failure(self):
        for reply, error in [({"result": 6, "error": "provider-secret"}, "api_error"),
                             ({"result": 6}, "invalid_response"), (b"provider-secret", "invalid_response"),
                             (None, "connection_error")]:
            self.server(overrides={"version": reply})
            self.assertEqual(self.cli(self.path, "--publish")["error"], error)
        self.assertEqual(self.actions, ["version"] * 4)

    def blocked(self):
        calls = list(self.actions)
        replay = self.cli(self.path, "--publish")
        self.assertEqual(replay["error"], "reconciliation_needed")
        self.assertEqual(self.actions, calls)

    def check_incomplete(self, error, ids):
        result = self.cli(self.path, "--publish")
        self.assertEqual(result["error"], error)
        self.assertTrue(result["reconciliationNeeded"])
        state = self.receipt()
        self.assertEqual(state["noteIds"], ids)
        self.assertEqual(state["error"], error)
        self.assertNotEqual(state["phase"], "complete")
        self.assertEqual(self.actions.count("addNotes"), 1)
        self.blocked()

    def test_partial(self):
        self.server()
        self.results["addNotes"] = [11, None]
        self.results["notesInfo"].pop()
        self.results["cardsInfo"].pop()
        self.check_incomplete("partial_write", [11, None])
        self.assertEqual(self.http.calls[-2]["params"], {"notes": [11]})
        self.assertEqual(self.http.calls[-1]["params"], {"cards": [111]})
        self.assertEqual(self.receipt()["cardIds"], [111])

    def test_short_write(self):
        self.server()
        self.results["addNotes"] = [11]
        self.check_incomplete("partial_write", [11])

    def test_invalid_ids(self):
        self.server()
        self.results["addNotes"] = [True, "provider-secret"]
        self.check_incomplete("partial_write", [None, None])

    def test_dropped_response(self):
        self.server(overrides={"addNotes": None})
        self.check_incomplete("connection_error", [])
        self.assertEqual(self.receipt()["phase"], "uncertain")

    def test_ambiguous_deck(self):
        self.server(missing=True, overrides={"createDeck": None})
        self.assertEqual(self.cli(self.path, "--publish")["error"], "connection_error")
        self.assertEqual(self.receipt()["phase"], "uncertain")
        self.assertNotIn("addNotes", self.actions)
        self.blocked()

    def test_write_api_error(self):
        self.server(overrides={"addNotes": {"error": "provider-secret", "result": None}})
        self.check_incomplete("api_error", [])

    def test_bad_write_json(self):
        self.server(overrides={"addNotes": b"provider-secret"})
        self.check_incomplete("invalid_response", [])

    def test_failed_readback(self):
        self.server(overrides={"notesInfo": None})
        self.check_incomplete("connection_error", [11, 12])

    def test_fields(self):
        self.server()
        self.results["notesInfo"][1]["fields"]["Back"]["value"] = "provider-secret"
        self.check_incomplete("field_mismatch", [11, 12])

    def test_tags(self):
        self.server()
        self.results["notesInfo"][0]["tags"] = ["two"]
        self.check_incomplete("tag_mismatch", [11, 12])

    def test_deck(self):
        self.server()
        self.results["cardsInfo"][1]["deckName"] = "Maths"
        self.check_incomplete("deck_or_card_mismatch", [11, 12])

    def test_missing_card(self):
        self.server()
        self.results["cardsInfo"].pop()
        self.check_incomplete("invalid_readback", [11, 12])

    def test_interrupted_or_corrupt(self):
        digest = self.cli(self.path, ok=True)["sha256"]
        root = self.work / ".anki-private/receipts"
        root.mkdir(parents=True)
        path = root / (digest + ".json")
        for raw in [json.dumps(dict(sha256=digest, phase="addNotes")), "{", "[]",
                    json.dumps(dict(phase="complete", sha256=digest, noteIds=["provider-secret"]))]:
            path.write_text(raw)
            self.blocked()

    def test_storage_error(self):
        (self.work / ".anki-private").touch()
        self.assertEqual(self.cli(self.path, "--publish")["error"], "receipt_error")
        self.assertEqual(self.actions, [])

    def test_malformed_template(self):
        self.server()
        self.results["modelTemplates"] = {"Card 1": None}
        self.cli(self.path, "--publish")
        self.assertEqual(self.actions[-1], "modelTemplates")

    def test_similar_deck(self):
        self.server()
        self.results["deckNames"] = ["AI staging"]
        self.cli(self.path, "--publish")
        self.assertEqual(self.actions[-1], "deckNames")

    def test_http_error(self):
        self.http.status = 503
        self.server(overrides={"version": b"provider-secret"})
        self.assertEqual(self.cli(self.path, "--publish")["error"], "http_error")
        self.assertEqual(self.actions, ["version"])

    def test_locked_batch(self):
        digest = self.cli(self.path, ok=True)["sha256"]
        root = self.work / ".anki-private/receipts"
        root.mkdir(parents=True)
        with (root / (digest + ".lock")).open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.blocked()

    def test_empty_math_and_markup(self):
        for back in [r"\( \)", "<b/>answer", r"\(x &lt; \)", r"\[&gt; 3\]",
                     "<div>&#8203;</div>", r"\(x &lt; &lt; 3\)"]:
            with self.subTest(back=back):
                self.path.write_text(json.dumps(dict(BATCH, cards=[dict(CARD, back=back)])))
                self.cli(self.path)

    def test_partial_readback_failed(self):
        self.server(overrides={"notesInfo": None})
        self.results["addNotes"] = [None, 12]
        self.check_incomplete("partial_write", [None, 12])
        self.assertEqual(self.receipt()["readbackError"], "connection_error")
        self.assertEqual(self.http.calls[-1]["params"], {"notes": [12]})
