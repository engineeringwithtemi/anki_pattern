"""No network. Exercise the CLI with bounded HTTP transport and caption client doubles."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from card_creation import intake
from tests.test_intake import two_page_pdf

FIX = Path(__file__).parent / "fixtures"


class Offline(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state = self.root / "private"
        self.enterContext(patch.dict(os.environ, ANKI_PATTERN_STATE_DIR=str(self.state)))
        self.addCleanup(os.umask, os.umask(0o077))
        # Never fall through to a real connection, even on a regression.
        self.enterContext(patch("socket.create_connection", side_effect=AssertionError("network")))

    def cli(self, *args, error=False):
        stream = StringIO()
        with patch.object(sys, "argv", ["intake", *map(str, args)]), redirect_stdout(stream):
            code = intake.main()
        self.assertEqual(code, int(error), stream.getvalue())
        return json.loads(stream.getvalue())

    def fails(self, *args):
        return self.cli(*args, error=True)["error"]

    def check_resume(self, *args, ref):
        result = self.cli(*args)
        job = result["job"]
        self.assertFalse(result["resumed"])
        self.cli("coverage", job, ref, "covered")
        draft = [{"front": "Question", "source_refs": [ref]}]
        self.cli("drafts", job, json.dumps(draft))
        self.fails("drafts", job, json.dumps([dict(draft[0], source_refs=["cue:99"])]))
        self.fails("coverage", job, "cue:99", "covered")
        before = self.cli("show", job)
        self.assertEqual(self.cli(*args), dict(result, resumed=True))
        self.assertEqual(before, self.cli("show", Path(job).name))
        self.assertEqual(before["drafts"], draft)
        self.assertEqual(before["coverage"][0], {"ref": ref, "disposition": "covered"})
        return before


class Supplied(Offline):
    def test_formats(self):
        for name in ("lesson.srt", "lesson.vtt", "segments.json"):
            with self.subTest(name=name):
                path = FIX / name
                m = self.check_resume("intake", path, ref="cue:1")
                self.assertEqual(m["source"], name)
                self.assertEqual(m["fingerprint"], sha256(path.read_bytes()).hexdigest())
                first = dict(ref="cue:1", text="Initial quantity\nplus net change.",
                             start=1.25, duration=2.25)
                if name != "lesson.srt":
                    first["speaker"] = "Sam"
                self.assertEqual(m["sections"], [first, dict(ref="cue:2", start=64,
                                 duration=2.05, text="Check the units.")])

    def test_malformed(self):
        stamp = "00:00:00,000 --> 00:00:01,000"
        good = dict(start=1, text="caption", duration=1)
        for suffix, content in [
            ("vtt", "WEBVTT\n\nNOTE empty"), ("vtt", "00:00.000 --> 00:01.000\nx"),
            ("vtt", "WEBVTT\n\n00:00.000 --> 00:01.000\n"),
            ("srt", f"1\n{stamp}\nA\n2\n{stamp}\nB"),
            ("srt", "1\n00:70:00,000 --> 01:20:00,000\nhello"),
            ("srt", "1\n00:00:02,000 --> 00:00:01,000\nhello"),
            ("srt", f"1\n00:00:02,000 --> 00:00:03,000\nA\n\n2\n{stamp}\nB"),
            ("srt", "1\n" + "1" * 400 + ":00:00,000 --> 01:20:00,000\nhello"),
            ("vtt", "WEBVTT\n\n00:00.000 --> 00:01.000\n<v Sam>one</v><v Alex>two</v>"),
            ("json", "[]"), ("json", '{"text":"no timings"}'),
            ("json", json.dumps([good, dict(good, start=0)])),
            *(("json", json.dumps([dict(good, **bad)])) for bad in
              [dict(start=True), dict(duration=0), dict(start=-1), dict(start=float("nan")),
               dict(speaker=" "), dict(text=""), dict(duration="1"), dict(extra=1)]),
        ]:
            with self.subTest(content=content):
                src = self.root / ("bad." + suffix)
                src.write_text(content)
                self.fails("intake", src)
                self.assertFalse(self.state.exists())

    def test_timing_revalidated_on_load(self):
        job = self.cli("intake", FIX / "segments.json")["job"]
        path = Path(job) / "manifest.json"
        original = path.read_text()
        for changes in (dict(start=0), dict(duration=-1), dict(speaker=4)):
            manifest = json.loads(original)
            manifest["sections"][1].update(changes)
            path.write_text(json.dumps(manifest))
            self.fails("show", job)


URL = "https://example.invalid/start?token=PRIVATE"


def response(body=b"", mime="text/plain", status=200, **headers):
    reply = Mock(status=status)
    reply.getheader.side_effect = {"Content-Type": mime, **headers}.get
    reply.read1.side_effect = BytesIO(body).read1
    return reply


class Articles(Offline):
    def setUp(self):
        super().setUp()
        self.http = self.enterContext(patch("http.client.HTTPSConnection"))

    def replies(self, *responses):
        self.http.return_value.getresponse.side_effect = responses

    def test_http_stdin_and_real_wire_format(self):
        # Let http.client parse a real status line, headers and chunked response.
        import http.client
        sock = Mock()
        sock.makefile.return_value = BytesIO(
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nTransfer-Encoding: chunked\r\n\r\n"
            b"5\r\nHello\r\n0\r\n\r\n")
        with patch.object(http.client.HTTPConnection, "connect", lambda conn: setattr(conn, "sock", sock)), \
                patch.object(sys, "stdin", StringIO("http://example.invalid/path?PRIVATE\n")):
            result = self.cli("url", "-")
        self.assertNotIn("PRIVATE", str(result))
        self.assertEqual(self.cli("show", result["job"])["sections"], [dict(ref="line:1", text="Hello")])

    def test_redirect_html(self):
        data = b"<script>ignore()</script>\r\n<p>PRIVATE &amp; example</p>"
        self.replies(*(response(status=s, Location="/end?key=PRIVATE") if s else
                       response(data, "text/html; charset=UTF-8") for s in [302, 0, 302, 0]))
        m = self.check_resume("url", URL, ref="line:2")
        self.assertEqual(m["fingerprint"], sha256(data).hexdigest())
        self.assertEqual(m["sections"], [dict(ref="line:2", text="PRIVATE & example")])
        p = m["provenance"]
        self.assertEqual(p["requested_url"], URL)
        self.assertEqual(p["final_url"], "https://example.invalid/end?key=PRIVATE")
        self.assertTrue(p["fetched_at"])
        self.assertEqual(p["content_type"], "text/html")
        self.assertGreater(self.http.call_args.kwargs["timeout"], 0)
        self.assertEqual(self.http.return_value.request.call_args.args[:2], ("GET", "/end?key=PRIVATE"))

    def test_pdf_text_and_provenance_isolation(self):
        pdf = two_page_pdf()
        self.replies(response(pdf, "application/pdf"), response(pdf, "application/pdf"),
                     response(b"\nplain"), response(b"\nplain"))
        self.check_resume("url", URL, ref="page:1")
        first = self.cli("url", URL)
        second = self.cli("url", URL + "2")
        self.assertNotEqual(first["job"], second["job"])
        self.assertNotIn("PRIVATE", str(first))
        self.assertEqual(self.cli("show", first["job"])["sections"][0]["ref"], "line:2")
        path = Path(first["job"]) / "manifest.json"
        m = json.loads(path.read_text())
        m["provenance"]["final_url"] = URL + "2"
        path.write_text(json.dumps(m))
        self.fails("show", first["job"])

    def test_unavailable_private_and_bounded(self):
        for reply in [TimeoutError(URL), OSError(URL), response(status=403), response(status=206),
                      response(status=302, Location="file:///PRIVATE"),
                      response(status=302, Location="https://[PRIVATE]"),
                      response(b"<title>Sign in</title><h1>Continue</h1>", "text/html"),
                      response(b"<h1>Authentication required</h1>", "text/html"),
                      response(b"<h1>JavaScript is required</h1>", "text/html"),
                      response(b"PRIVATE", "text/plain; charset=utf-16"),
                      response(status=302, Location="https://user:PRIVATE@host"),
                      response(b"PRIVATE", "image/jpeg"), response(b"PRIVATE", "application/pdf"),
                      response(b"PRIVATE", **{"Content-Length": "90"}), response(b" "),
                      response(b"PRIVATE" * 1300000),
                      response(b"<title>Login</title><input type=password>PRIVATE", "text/html"),
                      response(b"<p>Please enable JavaScript and cookies to continue</p>", "text/html"),
                      response(b"<title>Just a moment...</title>PRIVATE", "text/html"),
                      response(b"<title>Title only</title><script>app()</script>", "text/html")]:
            with self.subTest(reply=reply):
                self.replies(reply)
                self.assertNotIn("PRIVATE", self.fails("url", URL))
                self.assertFalse(self.state.exists())
        self.replies(*[response(status=301, Location="/loop") for _ in range(8)])
        self.assertIn("redirect", self.fails("url", URL))
        for url in ("file:///PRIVATE", "https://user:PRIVATE@host/", "https://host:PRIVATE/"):
            self.assertNotIn("PRIVATE", self.fails("url", url))
        self.assertFalse(self.state.exists())


class Video(Offline):
    def setUp(self):
        super().setUp()
        self.client = Mock()
        self.fetch = self.client.YouTubeTranscriptApi.return_value.fetch
        self.enterContext(patch.dict(sys.modules, youtube_transcript_api=self.client,
                                     requests=SimpleNamespace(Session=object)))
        self.video = "testVideo01"

    def test_api(self):
        self.fetch.return_value = SimpleNamespace(
            video_id=self.video, language_code="fr", language="French", is_generated=False,
            snippets=[SimpleNamespace(start=1.5, duration=3, text="Bonjour")])
        m = self.check_resume("video", self.video, "--language", "fr", ref="cue:1")
        self.fetch.assert_called_with(self.video, languages=["fr"])
        self.assertEqual(m["sections"], [dict(ref="cue:1", start=1.5, duration=3, text="Bonjour")])
        self.assertEqual(m["provenance"]["video_id"], self.video)
        self.assertEqual(m["provenance"]["language_code"], "fr")
        self.assertFalse(m["provenance"]["is_generated"])

    def test_wrong_track_or_invalid_timings(self):
        track = SimpleNamespace(video_id=self.video, language_code="fr", is_generated=False,
                                snippets=[SimpleNamespace(start=0, duration=1, text="a")])
        self.fetch.return_value = track
        self.fails("video", self.video)
        track.language_code = "en"
        track.snippets[0].duration = -1
        self.fails("video", self.video)
        self.assertFalse(self.state.exists())

    def test_no_invented_transcript(self):
        self.fails("video", "bad-id")
        self.fetch.assert_not_called()
        for err in ["TranscriptsDisabled", "VideoUnavailable", "NoTranscriptFound", "TimeoutError"]:
            self.fetch.side_effect = type(err, (Exception,), {})("PRIVATE")
            message = self.fails("video", self.video)
            self.assertNotIn("PRIVATE", message)
            self.assertIn("supplied", message)
        self.fetch.side_effect = None
        self.fetch.return_value = SimpleNamespace(video_id=self.video, language_code="en",
                                                  language="English", is_generated=True, snippets=[])
        self.fails("video", self.video)
        with patch.dict(sys.modules, youtube_transcript_api=None):
            self.assertFalse(self.cli("status")["video"]["available"])
            self.assertIn("youtube-transcript-api", self.fails("video", self.video))
        self.assertFalse(self.state.exists())
