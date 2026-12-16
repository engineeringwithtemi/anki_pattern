"""Check source examples. Rendering and learning quality still need human review."""
import html
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / "card_creation"


class Examples(unittest.TestCase):
    def preview(self, batch):
        wrapper = CARDS / "add_anki_cards.sh"
        self.assertNotIn("curl", wrapper.read_text())
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / "example.json"
            path.write_text(json.dumps(batch))
            p = subprocess.run([wrapper, path], capture_output=True, text=True, cwd=tmp)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(json.loads(p.stdout)["count"], len(batch["cards"]))

    def test_accumulation(self):
        batch = json.loads((CARDS / "accumulation.json").read_text())
        self.preview(batch)
        cards = {card["tags"][-1]: card for card in batch["cards"]}
        pool = cards["pool"]["back"]
        self.assertTrue(pool.startswith("<b>75 gallons</b>"))
        self.assertNotRegex(pool.lower(), "85|wait|recalculate|actually")
        self.assertIn("V(5)=100-25=75", pool)
        area = html.unescape(cards["signed-area"]["back"])
        for part in ("x>a", "above", "below", "x<a", "reverse", "x=a"):
            self.assertIn(part, area)
        self.assertIn("continuous", cards["ftc"]["front"])
        rule = cards["trapezoidal"]["back"]
        self.assertIn(r"y_0+2y_1+\cdots+2y_{n-1}+y_n", rule)
        self.assertIn(r"\Delta x", rule)
        self.assertIn("horizontal step size", rule)

    def test_examples(self):
        guide = (CARDS / "anki-card-example-usage.md").read_text()
        blocks = re.findall(r"\x60{3}json\n(.*?)\n\x60{3}", guide, re.S)
        self.assertTrue(blocks)
        for block in blocks:
            self.preview(json.loads(block))
        trig, table, code = json.loads(blocks[0])["cards"]
        self.assertIn(r"90^\circ &lt; \theta &lt; 180^\circ", trig["front"])
        self.assertIn(r"-\frac45", trig["back"])
        root = ET.fromstring("<root>" + table["back"] + "</root>")
        self.assertIn("margin:auto", root.find("table").get("style"))
        cells = root.findall(".//td") + root.findall(".//th")
        self.assertGreater(len(cells), 3)
        for cell in cells:
            self.assertIn("padding:0.5em", cell.get("style"))
        self.assertIn("font-family:monospace", code["back"])
        self.assertIn("<code>def square(x):\n    return x * x</code>", code["back"])
        self.assertIn('<img src="signed-area.svg" alt="', guide)
        self.assertIn("t − 1", (CARDS / "signed-area.svg").read_text())
