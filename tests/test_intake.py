"""Offline, synthetic sources only. PDF tests exercise Poppler itself."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from card_creation import intake

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "card_creation/intake.py"


def two_page_pdf(image_only=False):
    """A small PDF with a real page tree, content streams and cross-reference table."""
    first = b"BT /F1 16 Tf 30 100 Td (First page) Tj ET"
    second = b"BT /F1 16 Tf 30 100 Td (Second page) Tj ET"
    if image_only:
        second = b"q 80 0 0 80 20 20 cm BI /W 1 /H 1 /CS /G /BPC 8 ID \x80 EI Q"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 /MediaBox [0 0 200 200] "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Type /Page /Parent 2 0 R /Contents 6 0 R >>",
        b"<< /Type /Page /Parent 2 0 R /Contents 7 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for stream in (first, second):
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
    data = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += b"%d 0 obj\n%s\nendobj\n" % (i, obj)
    start = len(data)
    size = len(objects) + 1
    data += b"xref\n0 %d\n0000000000 65535 f \n" % size
    data += b"".join(b"%010d 00000 n \n" % n for n in offsets)
    return data + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, start)


class Intake(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = self.root / "private"
        self.env = dict(os.environ, ANKI_PATTERN_STATE_DIR=str(self.state))

    def runcli(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(CLI), *map(str, args)], cwd=cwd or self.root,
                              env=self.env, text=True, capture_output=True, timeout=15)

    def success(self, *args, **kwargs):
        result = self.runcli(*args, **kwargs)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def fails(self, *args):
        result = self.runcli(*args)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def source(self, name="notes.md", text="alpha\nbeta"):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_create_then_resume_preserves_review_data(self):
        src = self.source()
        one = self.success("intake", src)
        self.assertFalse(one["resumed"])
        mf = Path(one["job"]) / "manifest.json"
        data = json.loads(mf.read_text())
        data["drafts"] = [{"front": "Q", "source_refs": ["line:1"]}]
        data["coverage"][0]["disposition"] = "covered"
        mf.write_text(json.dumps(data))
        two = self.success("intake", src)
        self.assertTrue(two["resumed"])
        self.assertEqual(json.loads(mf.read_text())["drafts"], data["drafts"])
        self.assertEqual(json.loads(mf.read_text())["coverage"], data["coverage"])

    def test_html_removes_script_preserves_math_refs(self):
        src = self.source("a.html", "<p>α &lt; 3</p><script>bad()</script><style>.x{}</style>")
        out = self.success("intake", src)
        m = json.loads((Path(out["job"]) / "manifest.json").read_text())
        self.assertEqual(m["sections"][0]["ref"], "line:1")
        self.assertIn("α < 3", m["sections"][0]["text"])
        self.assertNotIn("bad()", str(m))
        self.assertNotIn(".x{}", str(m))

    def test_invalid_job_malformed_manifest_and_permissions(self):
        self.fails("show", "../escape")
        src = self.source("x.txt", "hello")
        job = Path(self.success("intake", src)["job"])
        mf = job / "manifest.json"
        for folder in (self.state, self.state / "jobs", job):
            self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
        self.assertEqual(mf.stat().st_mode & 0o777, 0o600)
        mf.write_text("{")
        self.fails("show", job.name)
        self.fails("intake", src)
        self.fails("coverage", job, "line:1", "covered")
        self.assertEqual(mf.read_text(), "{")
        mf.unlink()
        self.fails("intake", src)
        self.assertFalse(mf.exists())

    def test_source_failure_no_job(self):
        self.fails("intake", self.root / "missing.txt")
        self.assertFalse((self.state / "jobs").exists())

    def test_coverage_and_draft_update(self):
        src = self.source("s.txt", "A\nB")
        j = self.success("intake", src)["job"]
        self.success("coverage", j, "line:1", "covered")
        draft = {"front": "F", "source_refs": ["line:1"]}
        self.success("drafts", j, json.dumps([draft]))
        m = self.success("show", Path(j).name)
        self.assertEqual(m["coverage"][0]["disposition"], "covered")
        self.assertEqual(len(m["drafts"]), 1)
        self.assertEqual(m["drafts"], [draft])

    def test_full_fingerprint_and_cwd_independence(self):
        src = self.source()
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        other = self.root / "other"
        other.mkdir()
        job = self.success("intake", src.name)["job"]
        self.assertEqual(job, str(self.state / "jobs" / digest))
        self.assertEqual(self.success("show", digest, cwd=other)["fingerprint"], digest)
        self.assertTrue(self.success("intake", src, cwd=other)["resumed"])
        self.assertTrue(self.success("intake", self.source("copy.txt"))["resumed"])
        src.write_text("changed")
        changed = self.success("intake", src)
        self.assertFalse(changed["resumed"])
        self.assertNotEqual(job, changed["job"])
        self.assertEqual(self.success("show", job)["sections"][0]["text"], "alpha")

    def test_default_state_follows_script(self):
        script = self.root / "checkout/card_creation/intake.py"
        script.parent.mkdir(parents=True)
        shutil.copyfile(CLI, script)
        state = script.parent.parent / ".anki-private"
        state.mkdir()
        state.chmod(0o775)
        del self.env["ANKI_PATTERN_STATE_DIR"]
        src = self.source()
        with patch(__name__ + ".CLI", script):
            job = self.success("intake", src)["job"]
            self.assertEqual(Path(job).parent, state / "jobs")
            self.assertEqual(state.stat().st_mode & 0o777, 0o700)
            self.assertTrue(self.success("intake", src, cwd=script.parent)["resumed"])

    def test_code_indentation_utf8_and_line_numbers(self):
        src = self.source("sample.py", "# λ\r\n\r\ndef f(x):\n    return x < 2\n")
        job = self.success("intake", src)["job"]
        self.assertEqual(self.success("show", job)["sections"], [
            {"ref": "line:1", "text": "# λ"},
            {"ref": "line:3", "text": "def f(x):"},
            {"ref": "line:4", "text": "    return x < 2"},
        ])

    def test_html_multiline_positions_and_inline_math(self):
        src = self.source("math.htm", "<STYLE>\n.hidden {}\n</STYLE>\n<script>x\ny</script>\n"
                          "<p title='a > b'>\\(0 &lt; <b>x</b> &#x2264; 5\\)\nβ &amp; γ</p>")
        job = self.success("intake", src)["job"]
        sections = self.success("show", job)["sections"]
        self.assertEqual([(s["ref"], s["text"]) for s in sections],
                         [("line:6", r"\(0 < x ≤ 5\)"), ("line:7", "β & γ")])

    def test_two_page_pdf_snapshot_and_provenance(self):
        src = self.root / "fixture.pdf"
        data = two_page_pdf()
        src.write_bytes(data)

        def read_once(path):
            self.assertEqual(path, src)
            path.write_bytes(b"changed after read")
            return data

        with patch.dict(os.environ, self.env), patch.object(Path, "read_bytes", autospec=True,
                                                            side_effect=read_once) as read:
            job = intake.run(argparse.Namespace(cmd="intake", source=src))["job"]
            read.assert_called_once_with(src)
        manifest = self.success("show", job)
        self.assertEqual(manifest["fingerprint"], hashlib.sha256(data).hexdigest())
        self.assertEqual(manifest["sections"], [{"ref": "page:1", "text": "First page"},
                                                {"ref": "page:2", "text": "Second page"}])
        self.success("coverage", job, "page:2", "deferred")
        self.fails("coverage", job, "line:2", "covered")
        self.assertEqual(self.success("show", job)["coverage"][1]["disposition"], "deferred")

    def test_failed_extraction_never_creates_job(self):
        cases = [("empty.md", b"  \n", "no extractable"),
                 ("hidden.html", b"<script>bad()</script>", "no extractable"),
                 ("broken.html", rb"<p>\(0<x<3\)</p>", "escape literal"),
                 ("bad.txt", b"\xff", "decode"), ("binary.js", b"x\x00", "binary"),
                 ("unknown.zip", b"test", "unsupported"), ("broken.pdf", b"bad", "PDF"),
                 ("scan.pdf", two_page_pdf(image_only=True), "page 2 has no extractable text")]
        for name, data, error in cases:
            with self.subTest(name=name):
                src = self.root / name
                src.write_bytes(data)
                self.assertIn(error, self.fails("intake", src))
                self.assertFalse((self.state / "jobs").exists())

    def test_import_update_and_resume(self):
        src = self.source()
        job = self.success("intake", src)["job"]
        first = {"id": "a", "front": "A?", "source_refs": ["line:1"]}
        second = {"front": "B?", "source_refs": ["line:2"]}
        batch = self.source("drafts.json", json.dumps([first, second]))
        self.success("drafts", job, "--file", batch)
        updated = dict(first, front="A or B?", back="B", tags=["example"],
                       source_refs=["line:1", "line:2"])
        self.success("drafts", job, json.dumps([updated]))
        self.success("drafts", job, json.dumps([dict(second, back="B")]))
        self.success("coverage", job, "line:2", "skipped")
        mf = Path(job) / "manifest.json"
        before = mf.read_bytes()
        self.assertTrue(self.success("intake", src)["resumed"])
        self.assertEqual(before, mf.read_bytes())
        self.assertEqual(mf.stat().st_mode & 0o777, 0o600)
        data = self.success("show", job)
        self.assertEqual(data["drafts"], [updated, dict(second, back="B")])
        self.assertEqual(data["coverage"], [{"ref": "line:1", "disposition": "unreviewed"},
                                            {"ref": "line:2", "disposition": "skipped"}])

    def test_invalid_edits_are_atomic(self):
        job = self.success("intake", self.source())["job"]
        mf = Path(job) / "manifest.json"
        self.success("coverage", job, "line:1", "covered")
        before = mf.read_bytes()
        self.fails("coverage", job, "line:3", "covered")
        self.fails("coverage", job, "line:1", "bogus")
        good = {"front": "Q", "source_refs": ["line:1"]}
        for change in (dict(front=" "), dict(id=1), dict(back=[]), dict(tags="bad"), dict(extra=1),
                       dict(front="\ud800"),
                       *(dict(source_refs=refs) for refs in
                         ([], "line:1", ["page:1"], ["line:1", "line:3"], ["line:1"] * 2, [{}]))):
            with self.subTest(change=change):
                bad = {**good, "id": "second", **change}
                self.fails("drafts", job, json.dumps([good, bad]))
        for raw in ("{", "[]", "{}", "null", "[{}]", json.dumps([good, good]),
                    '[{"front":"A","front":"B","source_refs":["line:1"]}]'):
            self.fails("drafts", job, raw)
        self.assertEqual(mf.read_bytes(), before)

    def test_reject_inconsistent_manifests(self):
        src = self.source()
        job = self.success("intake", src)["job"]
        mf = Path(job) / "manifest.json"
        m = json.loads(mf.read_bytes())
        for bad in ([], {}, dict(m, source="../source.md"), dict(m, fingerprint="f" * 64),
                    dict(m, sections=[None, {}]), dict(m, sections=m["sections"][:1] * 2),
                    dict(m, coverage=[]), dict(m, coverage=m["coverage"][::-1]),
                    dict(m, drafts=[{"front": "Q", "source_refs": ["line:3"]}])):
            with self.subTest(bad=bad):
                raw = json.dumps(bad)
                mf.write_text(raw)
                self.fails("intake", src)
                self.fails("show", job)
                self.fails("coverage", job, "line:1", "covered")
                self.assertEqual(mf.read_text(), raw)

    def test_incompatible_extraction_never_replaces_sections(self):
        html = self.source("a.html", "<p>x</p>")
        job = self.success("intake", html)["job"]
        before = self.success("show", job)
        self.fails("intake", self.source("a.txt", html.read_text()))
        self.assertEqual(self.success("show", job), before)

    def test_job_paths_and_symlinks_cannot_escape(self):
        src = self.source()
        job = Path(self.success("intake", src)["job"])
        for bad in (job.name[:16], "x" * 64, "../jobs/" + job.name, job / "manifest.json",
                    self.root / job.name, f"{job}/../{job.name}"):
            self.assertIn("invalid job", self.fails("show", bad))
        original = self.root / "original"
        job.rename(original)
        job.symlink_to(original)
        self.fails("intake", src)
        self.fails("show", job)
        job.unlink()
        original.rename(job)
        mf = job / "manifest.json"
        mf.rename(original)
        before = original.read_bytes()
        mf.symlink_to(original)
        self.fails("show", job)
        self.fails("coverage", job, "line:1", "skipped")
        self.assertTrue(mf.is_symlink())
        self.assertEqual(before, original.read_bytes())

    def test_private_creation_and_failed_replace(self):
        src = self.source()
        mask = os.umask(0)
        try:
            job = Path(self.success("intake", src)["job"])
        finally:
            os.umask(mask)
        mf = job / "manifest.json"
        before = mf.read_bytes()
        updated = json.loads(before)
        updated["coverage"][0]["disposition"] = "covered"

        def fail_replace(tmp, target):
            self.assertEqual(Path(tmp).parent, job)
            self.assertEqual(Path(tmp).stat().st_mode & 0o777, 0o600)
            self.assertEqual(target, mf)
            raise OSError("simulated replace failure")

        with patch.object(os, "replace", side_effect=fail_replace):
            with self.assertRaisesRegex(OSError, "simulated replace failure"):
                intake.save(mf, updated)
        self.assertEqual(list(job.iterdir()), [mf])
        self.assertEqual(mf.read_bytes(), before)
