"""Compile source-linked drafts. No card data chooses executable modules or paths."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import types
import zlib
from xml.etree import ElementTree as ET

if __package__:
    from .anki_publish import is_id, require
else:
    from anki_publish import is_id, require


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def private_bytes(path):
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid()
            and stat.S_IMODE(st.st_mode) == 0o600 and st.st_nlink == 1, "unsafe_artifact")
    return path.read_bytes()


def plain(value):
    return isinstance(value, str) and re.search(r"[^\s\u200b-\u200d\ufeff]", value) and not re.search(
        r"[\x00-\x08\x0b-\x1f\ud800-\udfff]|\[\s*(?:/?anki:|type:|sound\s*:|/?latex\]|\$\$?\])", value, re.I)


ELEMENTS = set("b strong em i br div p span sub sup ul ol li table caption thead tbody tr th td".split())
CLOZE = re.compile(r"\{\{c([1-9][0-9]?)::([^{}<>]+?)\}\}")
TEX = set(r"""frac dfrac tfrac sqrt text mathrm mathbf mathbb mathcal operatorname left right
Delta delta alpha beta gamma Gamma theta Theta lambda mu pi sigma Sigma omega Omega phi
epsilon tau rho eta kappa nu xi chi psi varphi
int iint sum prod lim sin cos tan log ln exp arcsin arccos arctan max min infty
partial nabla cdot times div pm mp le ge lt gt leq geq ne neq approx equiv sim propto
to mapsto rightarrow Rightarrow implies iff in notin subset subseteq cup cap mid vert
lvert rvert lVert rVert langle rangle binom overline bar hat vec dots cdots ldots
quad qquad degree circ forall exists neg land lor emptyset ell displaystyle""".split())


def check_math(text):
    require(not re.search(r"&(lt|gt|amp|#\w+);|\$\$", text), "double_escape_or_dollar_math")
    closing = None
    outside = []
    end = 0
    for match in re.finditer(r"\\([][()])", text):
        token = match[1]
        if closing is None:
            closing = {"(": ")", "[": "]"}.get(token)
            require(closing, "invalid_math")
            outside.append(text[end:match.start()])
            start = match.end()
            continue
        expr = text[start:match.start()].strip()
        require(token == closing and expr and not re.search(
            r"^[=<>]|[=<>+*/-]$|[<>]\s*[<>]|\^\^|%|#", expr), "invalid_math")
        depth = 0
        for char in expr:
            depth += (char == "{") - (char == "}")
            require(depth >= 0, "invalid_math")
        require(depth == 0, "invalid_math")
        for cmd in re.findall(r"\\([a-zA-Z]+|.)", expr):
            require(cmd in TEX or cmd in ",;:! |", "unsupported_tex")
        closing = None
        end = match.end()
    require(closing is None, "invalid_math")
    prose = " ".join([*outside, text[end:]])
    # MathJax also scans for environments outside normal delimiters.
    require("\\" not in prose, "unsupported_tex_outside_math")
    return prose


def table_style(table):
    rows = []
    for child in table:
        if child.tag in ("tbody", "thead"):
            require(len(child) and all(row.tag == "tr" for row in child), "invalid_table")
            rows.extend(child)
        elif child.tag != "caption":
            rows.append(child)
    require(len(rows) >= 2 and len(rows[0]), "invalid_table")
    for i, row in enumerate(rows):
        require(row.tag == "tr" and len(row) == len(rows[0]), "invalid_table")
        for cell in row:
            require(cell.tag in (("th", "td") if i else ("th",)) and
                    plain("".join(cell.itertext())), "invalid_table")
            cell.set("style", "padding:0.5em;border:1px solid currentColor;overflow-wrap:anywhere")
    table.set("style", "margin:0.6em auto;border-collapse:collapse;max-width:100%;text-align:center")


def field(value, cloze=False):
    require(plain(value) and len(value) <= 30000, "invalid_field")
    require(not re.search(r'[<>]', re.sub(r'<br ?/>|</?[a-z]+>', '', value)), "unsupported_html")
    try:
        root = ET.fromstring("<root>" + value.replace("<br>", "<br/>") + "</root>")
    except ET.ParseError:
        require(False, "invalid_html")
    text = "".join(root.itertext())
    require(plain(text), "invalid_field")
    for el in root.iter():
        require(el is root or el.tag in ELEMENTS, "unsupported_html")
        if el.tag == "br":
            require(not len(el) and not el.text, "invalid_html")
        if el.tag == "table":
            table_style(el)
        for child in el:
            if child.tag in {"thead", "tbody", "caption", "tr", "td", "th"}:
                parents = {"tr": ("table", "thead", "tbody"), "th": ("tr",), "td": ("tr",)}
                require(el.tag in parents.get(child.tag, ("table",)), "invalid_table")
    ordinals = set()
    for chunk in root.itertext():
        outside = check_math(chunk)
        require(not re.search(r"\{\{c[0-9]+::", chunk, re.I) or
                (cloze and CLOZE.findall(chunk) == CLOZE.findall(outside)), "invalid_cloze")
        if cloze:
            for match in CLOZE.finditer(chunk):
                require(plain(match[2].split("::")[0]) and "\\" not in match[2], "invalid_cloze")
                ordinals.add(int(match[1]) - 1)
            outside = CLOZE.sub("", outside)
        require("{{" not in outside and "}}" not in outside, "invalid_cloze")
    require(bool(ordinals) == cloze, "invalid_cloze")
    return ET.tostring(root, encoding="unicode", method="html")[6:-7], sorted(ordinals)


def png_name(data):
    require(32 < len(data) <= 5_000_000 and data[:8] == b"\x89PNG\r\n\x1a\n"
            and data[12:16] == b"IHDR" and data[-8:-4] == b"IEND", "invalid_png")
    w, h = struct.unpack(">II", data[16:24])
    require(0 < w <= 4096 and 0 < h <= 4096, "invalid_png")
    # Reject damaged and animated files before they enter the job. Chromium
    # must still decode the raster and report its visible dimensions.
    pos, pixels = 8, False
    while pos < len(data):
        require(pos + 12 <= len(data), "invalid_png")
        size, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + size
        require(end + 4 <= len(data) and kind not in (b"acTL", b"fcTL", b"fdAT") and
                zlib.crc32(data[pos+4:end]) == struct.unpack_from(">I", data, end)[0],
                "invalid_png")
        if pos == 8:
            require(size == 13, "invalid_png")
        if kind == b"IDAT":
            pixels = True
        if kind == b"IEND":
            require(pixels and size == 0 and end + 4 == len(data), "invalid_png")
            return "ap-" + sha(data) + ".png"
        pos = end + 4
    require(False, "invalid_png")


def greg_path():
    override = os.environ.get("ANKI_PATTERN_GREG")
    if override:
        path = Path(override)
        require(path.is_absolute(), "invalid_greg_path")
        return path
    for parent in ("Library/Application Support/Anki2", ".local/share/Anki2"):
        for module in (Path.home() / parent / "addons21").glob("*/pygments_highlighter.py"):
            if (module.parent / "manifest.json").is_file() and json.loads(
                    (module.parent / "manifest.json").read_bytes()).get("package") == "codehighlighterv2":
                return module.parent
    require(False, "set_ANKI_PATTERN_GREG")


def contrast_style(block, css):
    """Keep Greg's original CSS intact. Adjust only this snippet's token colours."""
    classes = {name for tag in block.select("span[class]") for name in tag["class"]}
    require("err" not in classes, "greg_error_token")
    rules = []
    pattern = r"(?m)^(:is\(\.night_mode, \.night-mode, \.nightMode\) )?\.gch-pygments (\.\w+|> pre) \{([^}]+)\}"
    for night, selector, body in re.findall(pattern, css.decode("utf8")):
        if selector != "> pre" and selector[1:] not in classes:
            continue
        match = re.search(r"\scolor: #([0-9a-f]{6});", body)
        if match:
            channels = bytes.fromhex(match[1])
            adjusted = bytes(round(0.7 * c + (76 if night else 0)) for c in channels)
            rules.append(f"{night}.ap-code.gch-pygments {selector}{{color:#{adjusted.hex()}}}")
    require(rules, "unsupported_greg_css")
    block.div["class"].append("ap-code")
    return "<style>" + "".join(rules) + "</style>"


def highlight(spec, media):
    import pygments
    import bs4
    language, text = spec.get("language"), spec.get("text")
    require(set(spec) <= {"language", "text", "side"} and plain(language) and plain(text)
            and len(text) <= 12000 and not re.search(r"\{\{c\d+::|\\[][()]|\$\$", text, re.I),
            "invalid_code")
    path = greg_path()
    manifest = json.loads((path / "manifest.json").read_bytes())
    require(manifest["package"] == "codehighlighterv2", "invalid_greg")
    # Import the actual formatter with its relative imports, without the Qt entrypoint.
    namespace = "_anki_pattern_greg_" + sha(str(path).encode())
    package = sys.modules.setdefault(namespace, types.ModuleType(namespace))
    package.__path__ = [str(path)]
    g = importlib.import_module(namespace + ".pygments_highlighter")
    require(language in g.SUPPORTED_LEXERS and g.get_lexer_by_name(language), "unsupported_language")
    block = g.highlight(g.PlainString(text), language, g.create_block_style())
    code = block.find("code")
    if code.get_text() == text + "\n":
        last = code.contents[-1]
        require(type(last) is bs4.NavigableString and last.endswith("\n"), "code_changed")
        last.replace_with(last[:-1])
    require(code.get_text() == text and block.select("pre code span[class]") and
            all(t.name in ("div", "pre", "code", "span") for t in block.find_all()), "code_changed")
    css = (path / "assets/_gch-pygments-solarized.css").read_bytes()
    require(b".gch-pygments" in css and b"nightMode" in css
            and not re.search(rb"@import|url\s*\(|<", css, re.I), "invalid_greg_css")
    name = "_ap-" + sha(css) + ".css"
    media[name] = css
    provenance = dict(version=manifest["version"], pygments=pygments.__version__, bs4=bs4.__version__,
                      formatter=sha((path / "pygments_highlighter.py").read_bytes()), css=name,
                      assets=(path / "assets/_gch-asset-version.txt").read_text().strip())
    block.pre["style"] = "text-align:left;font:16px/1.5 monospace;max-width:100%;box-sizing:border-box"
    extra = contrast_style(block, css)
    return f'<link rel="stylesheet" href="{name}">' + extra + str(block), provenance


def compile_note(job, draft, media):
    ident, model = draft.get("id"), draft.get("type", "Basic")
    action, nid = draft.get("action", "create"), draft.get("note_id")
    require(plain(ident) and model in ("Basic", "Cloze"), "invalid_identity_or_model")
    require((action == "create" and "note_id" not in draft) or
            (action == "update" and is_id(nid)), "invalid_action")
    tags = draft.get("tags", [])
    require(isinstance(tags, list) and all(isinstance(t, str) and re.fullmatch(r"[\w.:-]+", t)
            and not t.casefold().startswith("ap::") for t in tags)
            and len(set(t.casefold() for t in tags)) == len(tags), "invalid_tags")
    sides = {}
    sides["front"], ordinals = field(draft["front"], model == "Cloze")
    sides["back"], _ = field(draft["back"]) if "back" in draft else ("", [])
    provenance = None
    for key in ("image", "code"):
        if key not in draft:
            continue
        spec = draft[key]
        require(isinstance(spec, dict) and spec.get("side", "back") in sides, "invalid_attachment")
        if key == "image":
            name, alt = spec.get("name"), spec.get("alt")
            require(set(spec) <= {"name", "alt", "side", "original"} and plain(alt) and plain(name) and
                    re.fullmatch(r"ap-[a-f0-9]{64}\.png", name) and not re.search(r"[{}<>\\]", alt)
                    and (job / name).is_file(), "invalid_image")
            data = private_bytes(job / name)
            require(png_name(data) == name, "changed_image")
            if "original" in spec:
                name = spec["original"]
                require(action == "update" and plain(name)
                        and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,110}\.png", name),
                        "invalid_original_name")
            require(media.get(name, data) == data, "media_name_conflict")
            media[name] = data
            image = ET.Element("img", src=name, alt=alt, style="max-width:100%;height:auto")
            addition = "<div>" + ET.tostring(image, encoding="unicode", method="html") + "</div>"
        else:
            addition, provenance = highlight(spec, media)
        sides[spec.get("side", "back")] += addition
    require(sides["back"] or model == "Cloze", "missing_answer")
    fields = (dict(Front=sides["front"], Back=sides["back"]) if model == "Basic"
              else {"Text": sides["front"], "Back Extra": sides["back"]})
    identity = fingerprint([job.name, ident])
    if action == "create":
        tags = tags + ["ap::" + identity]
    return dict(id=ident, identity=identity, modelName=model, action=action, noteId=nid,
                tags=tags, fields=fields, ordinals=ordinals or [0], greg=provenance,
                source_refs=draft["source_refs"], purpose=draft.get("purpose"),
                preserve=draft.get("image", {}).get("original"))
