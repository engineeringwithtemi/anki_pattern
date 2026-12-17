"""Local source intake and provisional drafts. No network or Anki writes."""
import argparse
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

DEFAULT_ROOT = Path(__file__).resolve().parents[1] / ".anki-private"
TEXT = {".txt", ".md", ".py", ".js", ".csv"}
HTML = {".html", ".htm"}
DISPOSITIONS = ("unreviewed", "covered", "skipped", "deferred")


def require(condition, message):
    if not condition:
        raise ValueError(message)


class HTMLLines(HTMLParser):
    """Keep physical source positions even across markup and decoded entities."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.lines = {}
        self.hidden = None

    def handle_starttag(self, tag, attrs):
        # A raw inequality can swallow the following closing tag as markup.
        require("<" not in tag, "malformed HTML tag (escape literal < as &lt;)")
        if tag in ("script", "style"):
            self.hidden = tag
        elif tag in ("br", "p", "div", "li", "td", "th", "tr", "pre"):
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if tag == self.hidden:
            self.hidden = None

    def handle_data(self, data):
        if not self.hidden:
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


def extract(suffix, data):
    if suffix == ".pdf":
        return pdf_sections(data)
    require(suffix in TEXT | HTML, f"unsupported source type: {suffix}")
    text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    require("\x00" not in text, "binary source")
    if suffix in HTML:
        parser = HTMLLines()
        parser.feed(text)
        parser.close()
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
        require(isinstance(draft, dict) and draft.keys() <= {"front", "back", "id", "tags", "source_refs"}
                and nonblank(draft.get("front"))
                and all(nonblank(draft[k]) for k in ("back", "id") if k in draft), "invalid draft")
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
    require(isinstance(manifest, dict)
            and manifest.keys() == {"source", "fingerprint", "sections", "coverage", "drafts"}
            and manifest["fingerprint"] == digest, "invalid manifest or fingerprint")
    name = manifest["source"]
    require(nonblank(name) and Path(name).name == name
            and Path(name).suffix.lower() in TEXT | HTML | {".pdf"}, "invalid source name")
    sections, coverage = manifest["sections"], manifest["coverage"]
    require(isinstance(sections, list) and sections and isinstance(coverage, list)
            and len(coverage) == len(sections), "invalid sections or coverage")
    kind = "page" if name.lower().endswith(".pdf") else "line"
    previous = 0
    refs = set()
    for section, row in zip(sections, coverage):
        require(isinstance(section, dict) and section.keys() == {"ref", "text"}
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


def import_drafts(args, manifest, refs):
    raw = args.json
    if args.file:
        require(args.file.is_file(), "expected a local draft file")
        raw = args.file.read_text(encoding="utf-8")
    items = json.loads(raw, object_pairs_hook=unique_object)
    require(items, "empty draft import")
    drafts = draft_index(manifest["drafts"], refs)
    drafts.update(draft_index(items, refs))
    manifest["drafts"] = list(drafts.values())
    return dict(imported=len(items), total=len(drafts))


def run(args):
    root = Path(os.environ.get("ANKI_PATTERN_STATE_DIR", DEFAULT_ROOT))
    require(root.is_absolute() and ".." not in root.parts, "expected absolute state root")
    jobs = root / "jobs"
    creating = args.cmd == "intake"
    if creating:
        source = args.source
        require(source.is_file(), "expected a readable local source file")
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        sections = extract(source.suffix.lower(), data)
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
            manifest = dict(source=source.name, fingerprint=digest, sections=sections, drafts=[],
                            coverage=[dict(ref=s["ref"], disposition="unreviewed") for s in sections])
            save(path, manifest)
            return dict(job=str(job), sections=len(sections), resumed=False)
        manifest, refs = load(path, digest)
        if creating:
            require(sections == manifest["sections"], "source extraction differs from stored sections")
            return dict(job=str(job), sections=len(sections), resumed=True)
        if args.cmd == "show":
            return manifest
        if args.cmd == "coverage":
            require(args.ref in refs, "unknown coverage ref")
            row = next(r for r in manifest["coverage"] if r["ref"] == args.ref)
            row["disposition"] = args.disposition
            result = row
        elif args.cmd == "drafts":
            result = import_drafts(args, manifest, refs)
        else:
            return overlap(manifest, args.inventory)
        save(path, manifest)
        return result
    finally:
        os.close(fd)


def overlap(manifest, inventory):
    tokens = set(re.findall(r"\w+", " ".join(s["text"] for s in manifest["sections"]).lower()))
    matches = []
    for file in inventory:
        require(file.is_file(), "expected a local inventory file")
        for line in file.read_text(encoding="utf-8").splitlines():
            terms = sorted(tokens & set(re.findall(r"\w+", line.lower())))
            if terms:
                matches.append({"text": line[:300], "terms": terms[:12]})
    return dict(matches=matches, notice="Lexical overlap only; semantic novelty requires human review")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    intake = sub.add_parser("intake", help="extract a local file or resume by SHA-256")
    intake.add_argument("source", type=Path)
    show = sub.add_parser("show", help="read the private manifest")
    coverage = sub.add_parser("coverage", help="record a disposition for one source ref")
    drafts = sub.add_parser("drafts", help="import drafts by id or exact front")
    ov = sub.add_parser("overlap", help="compare words with local text inventories")
    for command in (show, coverage, drafts, ov):
        command.add_argument("job", help="full SHA-256 or returned job path")
    coverage.add_argument("ref")
    coverage.add_argument("disposition", choices=DISPOSITIONS)
    group = drafts.add_mutually_exclusive_group(required=True)
    group.add_argument("json", nargs="?", help="JSON array of drafts with front and source_refs")
    group.add_argument("--file", type=Path, help="read the JSON array from a private UTF-8 file")
    ov.add_argument("inventory", nargs="*", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        print(json.dumps(run(args), indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
