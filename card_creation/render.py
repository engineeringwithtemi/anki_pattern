"""Native anki renders both sides in a disposable collection. Chromium checks the pixels."""
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

if __package__:
    from .anki_publish import require
    from .rich import sha
else:
    from anki_publish import require
    from rich import sha

DRIVER = Path(__file__).with_suffix(".mjs")


def mathjax_path():
    override = os.environ.get("ANKI_PATTERN_MATHJAX")
    if override:
        choices = [Path(override)]
    else:
        choices = [Path("/Applications/Anki.app/Contents/Resources/aqt/data/web/js/vendor/mathjax"),
                   Path("/usr/share/anki/aqt/data/web/js/vendor/mathjax")]
        for base in (Path.home() / "Library/Application Support/AnkiProgramFiles",
                     Path.home() / ".local/share/AnkiProgramFiles",
                     Path("/Applications/Anki.app/Contents/Resources")):
            if base.is_dir():
                choices.extend(f.parent for f in base.rglob("tex-chtml-full.js"))
    for path in choices:
        if path.is_absolute() and (path / "tex-chtml-full.js").is_file():
            return path
    require(False, "set_ANKI_PATTERN_MATHJAX")


def native_pages(notes, target):
    from anki.collection import Collection
    pages = {}
    with tempfile.TemporaryDirectory(prefix="anki-pattern-native-") as temp:
        col = Collection(str(Path(temp) / "collection.anki2"))
        try:
            for index, item in enumerate(notes):
                model = col.models.by_name(item["modelName"])
                if target:
                    live = target["models"][item["modelName"]]
                    model["css"] = live["css"]
                    model["tmpls"][0].update(qfmt=live["Front"], afmt=live["Back"])
                    col.models.update_dict(model)
                note = col.new_note(model)
                for name, value in item["fields"].items():
                    note[name] = value
                col.add_note(note, 1)
                cards = note.cards()
                require(sorted(c.ord for c in cards) == item["ordinals"], "native_card_count")
                for card in cards:
                    for side, body in (("front", card.question()), ("back", card.answer())):
                        pages[f"{index}-{card.ord}-{side}"] = body
        finally:
            col.close()
    return pages


def document(body):
    return r"""<!doctype html><html><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src file:;
 style-src 'unsafe-inline' file:; img-src file:; font-src file:; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script defer src="mathjax/tex-chtml-full.js"></script>
<style>body.card { margin:0; padding:16px; box-sizing:border-box }
body.card.nightMode { color:#f5f5f5; background:#202124 }
</style></head><body class="card">""" + body + "</body></html>"


def browser(folder, pages):
    chrome = os.environ.get("ANKI_PATTERN_CHROME") or shutil.which("google-chrome") or shutil.which(
        "chromium") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    require(Path(chrome).is_absolute() and Path(chrome).is_file() and shutil.which("node"),
            "chrome_or_node_unavailable")
    env = {k: v for k, v in os.environ.items() if k in ("HOME", "PATH", "TMPDIR", "LANG", "LC_ALL")}
    with tempfile.TemporaryDirectory(prefix="anki-pattern-browser-") as profile:
        proc = subprocess.run(["node", str(DRIVER), chrome, profile, str(folder)],
                              input=json.dumps(list(pages)), capture_output=True, env=env,
                              timeout=105, text=True)
    require(proc.returncode == 0, "browser_render_failed")
    return json.loads(proc.stdout)


def render(folder, notes, drafts, media, target):
    pages = native_pages(notes, target)
    mathjax = mathjax_path()
    for src in mathjax.rglob("*"):
        if src.is_file():
            dest = folder / "mathjax" / src.relative_to(mathjax)
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            dest.write_bytes(src.read_bytes())
    for name, data in media.items():
        (folder / name).write_bytes(data)
    for name, body in pages.items():
        (folder / (name + ".html")).write_text(document(body), encoding="utf8")
    report = browser(folder, pages)
    expected = {(name, w, dark) for name in pages for w in (375, 900) for dark in (False, True)}
    for row in report["results"]:
        name = row["name"]
        key = (name, row["width"], row["dark"])
        require(key in expected, "render_matrix")
        expected.remove(key)
        body = pages[name]
        require(not row["bad"], "render_" + "_".join(row["bad"]) + "_" + name)
        require(row.get("mathjax") and row["math"] == len(re.findall(r"\\[\[(]", body)),
                "math_not_typeset_" + name)
        require(row["images"] == body.count("<img ") and row["cells"] ==
                len(re.findall(r"<t[dh] ", body)), "missing_content")
        spec = drafts[int(name.split("-")[0])].get("code")
        want_code = spec and (spec.get("side", "back") == "front" or name.endswith("back"))
        require(row.pop("code") == ([spec["text"]] if want_code else []), "render_code_changed")
        screenshot = (folder / row["filename"]).read_bytes()
        require(screenshot.startswith(b"\x89PNG"), "missing_screenshot")
        row["sha256"] = sha(screenshot)
    require(not expected, "render_matrix")
    report.update(anki=importlib.metadata.version("anki"), driver=sha(DRIVER.read_bytes()))
    return report


def validate_report(folder, plan):
    """A digest only identifies a report. Also require the full native render matrix."""
    report = plan["report"]
    expected = {(f"{i}-{ord_}-{side}", w, dark)
                for i, note in enumerate(plan["notes"]) for ord_ in note["ordinals"]
                for side in ("front", "back") for w in (375, 900) for dark in (False, True)}
    require(expected and report.get("anki") and report.get("version")
            and plan["artifacts"].get("mathjax/tex-chtml-full.js"), "missing_render")
    for row in report["results"]:
        name, width, dark = row["name"], row["width"], row["dark"]
        key = (name, width, dark)
        require(key in expected and row["bad"] == [] and row["mathjax"], "invalid_render")
        expected.remove(key)
        filename = f"{name}-{width}-{'dark' if dark else 'light'}.png"
        require(row["filename"] == filename and row["sha256"] == plan["artifacts"].get(filename)
                and name + ".html" in plan["artifacts"], "missing_render")
        with (folder / filename).open("rb") as image:
            header = image.read(24)
        require(header[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(header[16:20], "big") == width
                and int.from_bytes(header[20:24], "big") >= row["height"], "invalid_screenshot")
    require(not expected, "missing_render")
    require(plan["media"].items() <= plan["artifacts"].items(), "changed_render_media")
