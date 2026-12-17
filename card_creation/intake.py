"""Source-linked Anki jobs. Network access and reviewed publication are explicit."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = (Path.home() / ".anki-pattern" if BASE.name in ("site-packages", "dist-packages")
                else BASE / ".anki-private")
TEXT = {".txt", ".md", ".py", ".js", ".csv"}
HTML = {".html", ".htm"}
TIMED = {".srt", ".vtt", ".json"}
DISPOSITIONS = ("unreviewed", "covered", "skipped", "deferred")


def source_tools():
    # Keep the checkpoint's single-file local text/PDF path usable in isolation.
    if __package__:
        from . import sources
    else:
        import sources
    return sources


def require(condition, message):
    if not condition:
        raise ValueError(message)


class HTMLLines(HTMLParser):
    """Keep physical source positions even across markup and decoded entities."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.lines = {}
        self.hidden = None
        self.header = set()
        self.has_body_text = False

    def handle_starttag(self, tag, attrs):
        # A raw inequality can swallow the following closing tag as markup.
        require("<" not in tag, "malformed HTML tag (escape literal < as &lt;)")
        if tag in ("script", "style"):
            self.hidden = tag
        elif tag in ("head", "title"):
            self.header.add(tag)
        elif tag == "body":
            self.header.clear()
        elif tag in ("br", "p", "div", "li", "td", "th", "tr", "pre"):
            self.handle_data(" ")

    def handle_endtag(self, tag):
        self.header.discard(tag)
        if tag == self.hidden:
            self.hidden = None

    def handle_data(self, data):
        if not self.hidden:
            if not self.header and data.strip():
                self.has_body_text = True
            for i, part in enumerate(data.split("\n"), self.getpos()[0]):
                self.lines[i] = self.lines.get(i, "") + part

    def handle_entityref(self, name):
        self.handle_data(html.unescape(f"&{name};"))

    def handle_charref(self, name):
        self.handle_data(html.unescape(f"&#{name};"))


def pdf_sections(data):
    try:
        result = subprocess.run(["pdftotext", "-enc", "UTF-8", "-", "-"],
                                input=data, capture_output=True, timeout=60)
    except FileNotFoundError:
        raise ValueError("PDF intake requires Poppler pdftotext") from None
    except subprocess.TimeoutExpired:
        raise ValueError("PDF extraction timed out") from None
    require(result.returncode == 0 and not result.stderr, "unreadable PDF or extraction errors")
    # Poppler terminates every page, including blank pages, with a form feed.
    output = result.stdout.decode("utf-8")
    require(output.endswith("\f"), "missing PDF page boundaries")
    sections = []
    for i, text in enumerate(output[:-1].split("\f"), 1):
        require(text.strip(), f"page {i} has no extractable text (OCR unavailable)")
        sections.append({"ref": f"page:{i}", "text": text.rstrip("\n")})
    return sections


def extract(suffix, data, article=False):
    if suffix == ".pdf":
        return pdf_sections(data)
    require(suffix in TEXT | HTML | TIMED, f"unsupported source type: {suffix}")
    text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    require("\x00" not in text, "binary source")
    if suffix == ".json":
        return source_tools().timed_sections(json.loads(text, object_pairs_hook=unique_object))
    if suffix in TIMED:
        return source_tools().subtitles(text, suffix == ".vtt")
    if suffix in HTML:
        parser = HTMLLines()
        try:
            parser.feed(text)
            parser.close()
        except (AssertionError, OverflowError):
            raise ValueError("malformed HTML") from None
        require(not article or parser.has_body_text, "article unavailable, missing HTML body text")
        lines = ((i, line.strip()) for i, line in parser.lines.items())
    else:
        lines = enumerate(text.split("\n"), 1)
    sections = [{"ref": f"line:{i}", "text": line} for i, line in lines if line.strip()]
    require(sections, "no extractable text")
    return sections


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def nonblank(value):
    return isinstance(value, str) and value.strip() and not re.search(r"[\x00\ud800-\udfff]", value)


def draft_index(drafts, refs):
    require(isinstance(drafts, list), "expected a draft array")
    index = {}
    for draft in drafts:
        require(isinstance(draft, dict) and draft.keys() <= {"front", "back", "id", "tags", "source_refs", "purpose",
                "type", "action", "note_id", "image", "code"}
                and nonblank(draft.get("front"))
                and all(nonblank(draft[k]) for k in ("back", "id", "purpose") if k in draft), "invalid draft")
        tags = draft.get("tags", [])
        require(isinstance(tags, list) and all(map(nonblank, tags)), "invalid tags")
        links = draft.get("source_refs")
        require(isinstance(links, list) and links and all(nonblank(s) and s in refs for s in links)
                and len(set(links)) == len(links), "invalid draft source_refs")
        key = ("id", draft["id"]) if "id" in draft else ("front", draft["front"])
        require(key not in index, "duplicate draft key")
        index[key] = draft
    return index


def validate(manifest, digest):
    fields = {"source", "fingerprint", "sections", "coverage", "drafts"}
    require(isinstance(manifest, dict) and manifest.keys() in (fields, fields | {"provenance"}),
            "invalid manifest")
    name = manifest["source"]
    require(nonblank(name) and Path(name).name == name
            and Path(name).suffix.lower() in TEXT | HTML | TIMED | {".pdf"}, "invalid source name")
    key = manifest["fingerprint"]
    if "provenance" in manifest:
        key = source_tools().remote_key(name, key, manifest["provenance"])
    require(key == digest, "invalid manifest fingerprint or provenance")
    sections, coverage = manifest["sections"], manifest["coverage"]
    require(isinstance(sections, list) and sections and isinstance(coverage, list)
            and len(coverage) == len(sections), "invalid sections or coverage")
    kind = "page" if name.lower().endswith(".pdf") else "line"
    if Path(name).suffix.lower() in TIMED:
        kind = "cue"
        require(all(isinstance(s, dict) for s in sections), "invalid transcript")
        items = [{k: v for k, v in s.items() if k != "ref"} for s in sections]
        require(source_tools().timed_sections(items) == sections, "invalid transcript references")
        if "provenance" in manifest:
            require(hashlib.sha256(source_tools().canonical(items)).hexdigest() == manifest["fingerprint"],
                    "invalid transcript fingerprint")
    previous = 0
    refs = set()
    for section, row in zip(sections, coverage):
        require(isinstance(section, dict) and (kind == "cue" or section.keys() == {"ref", "text"})
                and nonblank(section["text"]) and nonblank(section["ref"]), "invalid section")
        ref = section["ref"]
        require(re.fullmatch(kind + r":[1-9][0-9]*", ref), "invalid source ref")
        number = int(ref.split(":")[1])
        require(number > previous and (kind != "page" or number == previous + 1), "invalid ref order")
        previous = number
        refs.add(ref)
        require(isinstance(row, dict) and row.keys() == {"ref", "disposition"}
                and row["ref"] == ref and row["disposition"] in DISPOSITIONS, "invalid coverage")
    draft_index(manifest["drafts"], refs)
    return refs


def sync_dir(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def private_dir(path, create=False):
    if create:
        try:
            path.mkdir(mode=0o700)
        except FileExistsError:
            pass
        else:
            sync_dir(path.parent)
            return True
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid(), "unsafe state directory")
    if stat.S_IMODE(info.st_mode) != 0o700:
        # Earlier checkouts can have an existing shared .anki-private directory.
        require(path == DEFAULT_ROOT, "state directory must have mode 0700")
        path.chmod(0o700)
    return False


def load(path, digest):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            and stat.S_IMODE(info.st_mode) == 0o600 and info.st_nlink == 1, "unsafe manifest")
    manifest = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    refs = validate(manifest, digest)
    return manifest, refs


def save(path, manifest):
    validate(manifest, path.parent.name)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp:
            json.dump(manifest, tmp, indent=2, allow_nan=False)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(name, path)
        sync_dir(path.parent)
    finally:
        Path(name).unlink(missing_ok=True)


def read_drafts(file, raw, refs):
    if file:
        require(file.is_file(), "expected a local draft file")
        raw = file.read_text(encoding="utf-8")
    items = json.loads(raw, object_pairs_hook=unique_object)
    require(items, "empty draft import")
    return draft_index(items, refs)


def import_drafts(args, manifest, refs):
    items = read_drafts(args.file, args.json, refs)
    drafts = draft_index(manifest["drafts"], refs)
    drafts.update(items)
    manifest["drafts"] = list(drafts.values())
    return dict(imported=len(items), total=len(drafts))


def new_job(args):
    provenance = None
    if args.cmd == "intake":
        require(args.source.is_file(), "expected a readable local source file")
        name, data = args.source.name, args.source.read_bytes()
    else:
        tools = source_tools()
        if args.cmd == "url":
            url = sys.stdin.readline().rstrip("\r\n") if args.url == "-" else args.url
            name, data, provenance = tools.article(url)
        else:
            name, data, provenance = tools.video(args.video_id, args.language)
        provenance["fetched_at"] = datetime.now(timezone.utc).isoformat()
    sections = extract(Path(name).suffix.lower(), data, article=args.cmd == "url")
    digest = hashlib.sha256(data).hexdigest()
    manifest = dict(source=name, fingerprint=digest, sections=sections, drafts=[],
                    coverage=[dict(ref=s["ref"], disposition="unreviewed") for s in sections])
    if provenance:
        if args.cmd == "url":
            tools.check_article(data, provenance["content_type"], sections)
        manifest["provenance"] = provenance
        digest = tools.remote_key(name, digest, provenance)
    validate(manifest, digest)
    return digest, manifest


def run(args):
    if args.cmd == "status":
        return source_tools().status()
    root = Path(os.environ.get("ANKI_PATTERN_STATE_DIR", DEFAULT_ROOT))
    require(root.is_absolute() and ".." not in root.parts, "expected absolute state root")
    jobs = root / "jobs"
    creating = args.cmd in ("intake", "url", "video")
    if creating:
        digest, incoming = new_job(args)
        sections = incoming["sections"]
    else:
        digest = Path(args.job).name
        require(re.fullmatch("[a-f0-9]{64}", digest)
                and args.job in (digest, str(jobs / digest)), "invalid job identifier")
    private_dir(root, creating)
    private_dir(jobs, creating)
    fd = os.open(jobs, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        job = jobs / digest
        path = job / "manifest.json"
        if private_dir(job, creating):
            save(path, incoming)
            return dict(job=str(job), sections=len(sections), resumed=False)
        manifest, refs = load(path, digest)
        if creating:
            require(sections == manifest["sections"], "source extraction differs from stored sections")
            return dict(job=str(job), sections=len(sections), resumed=True)
        if args.cmd in ("media", "preview", "preflight", "review", "publish", "reconcile"):
            if __package__:
                from . import workflow
            else:
                import workflow
            return workflow.run(args, job, manifest)
        if args.cmd == "show":
            return manifest
        if args.cmd == "coverage":
            require(args.ref in refs, "unknown coverage ref")
            row = next(r for r in manifest["coverage"] if r["ref"] == args.ref)
            row["disposition"] = args.disposition
            result = row
        elif args.cmd == "drafts":
            result = import_drafts(args, manifest, refs)
        elif args.cmd == "overlap":
            if __package__:
                from . import inventory
            else:
                import inventory
            batch = read_drafts(args.batch, None, refs) if args.batch else {}
            pending = {digest: draft_index(manifest["drafts"], refs)}
            for folder in sorted(jobs.iterdir()):
                if folder != job and re.fullmatch("[a-f0-9]{64}", folder.name):
                    private_dir(folder)
                    other, links = load(folder / "manifest.json", folder.name)
                    pending[folder.name] = draft_index(other["drafts"], links)
        if args.cmd != "overlap":
            save(path, manifest)
            return result
    finally:
        os.close(fd)
    # Release the state lock before reading the collection.
    return inventory.compare(args, digest, pending, batch, manifest["sections"])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # Avoid echoing private input or unrecognised arguments.
        print(json.dumps(dict(ok=False, error="invalid_arguments")))
        self.exit(2)


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="cmd", required=True)
    intake = sub.add_parser("intake", help="extract local text, code, HTML, PDF, SRT, VTT or segment JSON")
    intake.add_argument("source", type=Path)
    sub.add_parser("status", help="inspect local dependencies without networking")
    url = sub.add_parser("url", help="fetch an HTTP(S) article, PDF or text")
    url.add_argument("url", help="URL or - to read one private URL from stdin")
    video = sub.add_parser("video", help="retrieve an existing YouTube caption track")
    video.add_argument("video_id")
    video.add_argument("--language", default="en", help="exact language code (default en)")
    show = sub.add_parser("show", help="read the private manifest")
    coverage = sub.add_parser("coverage", help="record a disposition for one source ref")
    drafts = sub.add_parser("drafts", help="import drafts by id or exact front")
    ov = sub.add_parser("overlap", help="compare draft cues, answers and purposes with pending jobs and notes")
    for command in (show, coverage, drafts, ov):
        command.add_argument("job", help="full SHA-256 or returned job path")
    coverage.add_argument("ref")
    coverage.add_argument("disposition", choices=DISPOSITIONS)
    group = drafts.add_mutually_exclusive_group(required=True)
    group.add_argument("json", nargs="?", help="JSON array of drafts with front and source_refs")
    group.add_argument("--file", type=Path, help="read the JSON array from a private UTF-8 file")
    ov.add_argument("inventory", nargs="*", type=Path, help="legacy local text files")
    ov.add_argument("--batch", type=Path, help="preview a draft array without saving it")
    collection = ov.add_mutually_exclusive_group()
    collection.add_argument("--export", type=Path, help="local JSON note inventory")
    collection.add_argument("--query", help="explicit scoped AnkiConnect search on loopback")
    ov.add_argument("--port", type=int, help="AnkiConnect port with --query (default 8765)")
    for name, description in (
        ("media", "import a local PNG into a job"),
        ("preview", "render selected IDs locally, optionally with read-only target planning"),
        ("preflight", "check target profile and models without writing"),
        ("review", "record evidence for an exact preview"),
        ("publish", "stage the authorized batch and verify normal AnkiWeb sync"),
        ("reconcile", "verify an interrupted attempt using read-only calls"),
    ):
        cmd = sub.add_parser(name, help=description, allow_abbrev=False)
        cmd.add_argument("job")
        if name in ("preview", "preflight"):
            cmd.add_argument("--select", nargs="+", required=True, metavar="ID")
            cmd.add_argument("--profile", required=name == "preflight",
                             help="opt in to read-only loopback checks against this profile")
        if name in ("review", "publish", "reconcile"):
            cmd.add_argument("token", help="exact preview SHA-256")
        if name in ("media", "review"):
            cmd.add_argument("--file", required=True, type=Path)
        else:
            cmd.add_argument("--port", type=int, default=8765)
        if name == "publish":
            cmd.add_argument("--sync-port", type=int, default=3141,
                             help="loopback Anki MCP port for mandatory normal sync (default 3141)")
            cmd.add_argument("--authorize", required=True, help="review authorization digest")
            cmd.add_argument("--authorize-updates", action="store_true",
                             help="authorize the planned move to staging and in-place revisions")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        result = run(args)
        print(json.dumps(result, indent=2))
        if result.get("ok") is False:
            return 1
    except KeyboardInterrupt:
        print(json.dumps(dict(ok=False, error="interrupted",
                              reconciliationNeeded=args.cmd in ("publish", "reconcile"))))
        return 1
    except (OSError, ValueError, RecursionError) as exc:
        message = "file_access_error" if isinstance(exc, OSError) else str(exc)
        print(json.dumps({"error": message}))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
