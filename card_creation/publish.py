"""Legacy Basic preview and publication only. No AnkiWeb sync or workflow completion."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

from anki_publish import DECK, Failure, Incomplete, publish, require, unique_object


# Deliberately small HTML subset. Match tag boundaries before decoding entities.
TAG = re.compile(r'<br ?/>|</?[a-z]+(?: style="[^"<>]*")? ?>')
ELEMENTS = set("b strong em i br div span sub sup pre code ul ol li details summary "
               "table caption thead tbody tr th td".split())
STYLES = {"margin:auto", "max-width:100%", "border-collapse:collapse",
          "padding:0.5em", "text-align:center", "white-space:pre-wrap",
          "font-family:monospace"}


def check_field(value):
    require(isinstance(value, str), "invalid_field")
    require(not re.search(r"<(?:img|audio|video|source|object|svg)\b", value, re.I),
            "unsupported_media")
    require(not re.search(r"[<>]", TAG.sub("", value)), "escape_inequalities_or_unsupported_html")
    try:
        root = ET.fromstring("<root>" + value.replace("<br>", "<br/>") + "</root>")
    except (ET.ParseError, UnicodeError):
        raise Failure("invalid_html") from None
    for el in root.iter():
        if el is root:
            continue
        require(el.tag in ELEMENTS and set(el.attrib) <= {"style"}, "unsupported_html_or_media")
        style = el.get("style", "").rstrip(";")
        require(not style or set(style.split(";")) <= STYLES, "unsupported_style")
        require(el.tag != "br" or (not len(el) and not el.text), "invalid_html")
    text = "".join(root.itertext())
    require(re.search(r"[^\s\u200b-\u200d\ufeff]", text), "empty_field")
    require(not re.search(r"\[(sound:|/?latex\]|\$\$?\])", text, re.I), "unsupported_media")
    require(not re.search(r"{{c\d+::", text, re.I), "unsupported_cloze")
    require(not re.search(r"&(lt|gt|#0*6[02]|#x0*3[ce]);", text, re.I), "double_escape")
    for chunk in root.itertext():
        closing = None
        for match in re.finditer(r"\\([][()])", chunk):
            token = match.group(1)
            if closing:
                require(token == closing, "invalid_math")
                expression = chunk[start:match.start()].strip()
                require(expression and not re.search(r"^[<>]|[<>]$|[<>]\s*[<>]", expression),
                        "invalid_math")
                closing = None
            else:
                closing = {"(": ")", "[": "]"}.get(token)
                require(closing, "invalid_math")
                start = match.end()
        require(not closing, "invalid_math")


def load_batch(path):
    try:
        batch = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (OSError, ValueError, RecursionError):
        raise Failure("invalid_input") from None
    require(isinstance(batch, dict) and set(batch) == {"deckName", "cards"}, "invalid_batch")
    require(batch["deckName"] == DECK, "invalid_deck")
    cards = batch["cards"]
    require(isinstance(cards, list) and cards, "invalid_cards")
    fronts = set()
    for card in cards:
        require(isinstance(card, dict) and set(card) == {"type", "front", "back", "tags"}
                and card["type"] == "Basic", "invalid_card")
        check_field(card["front"])
        check_field(card["back"])
        require(card["front"] not in fronts, "duplicate_front")
        fronts.add(card["front"])
        tags = card["tags"]
        require(isinstance(tags, list) and all(isinstance(t, str) and
                re.fullmatch(r"[\w.:-]+", t) for t in tags)
                and len(set(t.casefold() for t in tags)) == len(tags), "invalid_tags")
    canonical = json.dumps(batch, sort_keys=True, separators=(",", ":")).encode()
    return cards, hashlib.sha256(canonical).hexdigest()


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Failure("invalid_arguments")


def main():
    parser = Parser(allow_abbrev=False, description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    digest = None
    try:
        args = parser.parse_args()
        require(1 <= args.port <= 65535, "invalid_port")
        cards, digest = load_batch(args.batch)
        result = dict(phase="preview", count=len(cards), sha256=digest)
        if args.publish:
            result.update(publish(cards, digest, args.port), publicationOnly=True, syncVerified=False)
        print(json.dumps(dict(ok=True, **result)))
        return 0
    except Failure as exc:
        code, reconcile = str(exc), isinstance(exc, Incomplete)
    except OSError:
        code, reconcile = "receipt_error", True
    except KeyboardInterrupt:
        code, reconcile = "interrupted", True
    print(json.dumps(dict(ok=False, error=code, sha256=digest, reconciliationNeeded=reconcile)))
    return 1


if __name__ == "__main__":
    sys.exit(main())
