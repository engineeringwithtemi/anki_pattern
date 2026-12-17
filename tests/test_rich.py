"""Structural gates are offline, including on hosts without the native extras."""
import tempfile
import unittest
from pathlib import Path

from card_creation.anki_publish import Failure
from card_creation import rich


def draft(**changes):
    return dict(dict(id="step", front="For n equal widths on [a,b], what is the step size?",
                     back=r"\(\Delta x=(b-a)/n\)", source_refs=["line:1"]), **changes)


class Structural(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job = Path(tmp.name)

    def compile(self, **changes):
        return rich.compile_note(self.job, draft(**changes), {})

    def test_unsafe_markup_and_math(self):
        for value in ('<img src="x" onerror="alert(1)"/>', '<script>x</script>',
                      '<b onclick="x">hi</b>', '<b>x', '<svg/>', '<!-- hello -->',
                      '[sound:hi.mp3]', '&#91;latex]a[/latex]', r'\(x=', r'\(\href{x}{y}\)',
                      r'\begin{align}\href{x}{y}\end{align}', '[anki:tts lang=en]Hi[/anki:tts]',
                      r'\(x=\)', r'\(x\]','<table><tr><td>x</td></tr></table>',
                      r'\(x<b>=</b>2\)', r'\(x &amp;lt; y\)', r'\(\frac{a}{b\)',
                      '<div style="display:none">answer</div>'):
            with self.subTest(value=value), self.assertRaises(Failure):
                self.compile(back=value)

    def test_table_and_formula(self):
        note = self.compile(back='<table><tr><th>Width</th></tr><tr><td>'
                             r'\(\Delta x=(b-a)/n\)</td></tr></table>')
        self.assertIn("padding:", note["fields"]["Back"])
        self.assertIn(r'\(\Delta x=(b-a)/n\)', note["fields"]["Back"])
        self.assertEqual(note["ordinals"], [0])

    def test_cloze(self):
        note = self.compile(type="Cloze", front="{{c2::two}} vs {{c1::one}} and {{c2::two}}")
        self.assertEqual(note["ordinals"], [0, 1])
        for value in ("{{c1::}}", "{{c0::zero}}", "{{c2::two", "none", "{{c1::one}} {{cX::bad}}"):
            with self.subTest(value=value), self.assertRaises(Failure):
                self.compile(type="Cloze", front=value)
        with self.assertRaises(Failure):
            self.compile(front="{{c1::one}}")

    def test_media_scope_and_actions(self):
        for edit in [dict(image=dict(name="../../file.png", alt="A")),
                     dict(image=dict(name="ap-"+"a"*64+".png", alt="A")),
                     dict(action="update"), dict(note_id=5), dict(action="delete"),
                     dict(tags=["duplicate", "Duplicate"])]:
            with self.assertRaises(Failure):
                self.compile(**edit)

    def test_corrupt_png_does_not_enter_job(self):
        from tests.test_native import diagram
        data = diagram()
        self.assertTrue(rich.png_name(data).endswith(".png"))
        for bad in (b"<svg onload='x'/>", data[:40] + b"damaged" + data[47:], data[:-1]):
            with self.assertRaises(Failure):
                rich.png_name(bad)

    def test_code_and_alt_text_are_compared(self):
        from types import SimpleNamespace
        from card_creation.inventory import compare
        first = draft(code=dict(language="Python", text="return circumference"))
        second = draft(id="diameter", front="Measure the circle",
                       image=dict(alt="Labelled circumference"))
        args = SimpleNamespace(inventory=[], export=None, query=None, port=None)
        report = compare(args, "job", {"job": {1:first, 2:second}}, {}, [])
        self.assertEqual(len(report["matches"]), 2)
        self.assertIn("code->image", report["matches"][0]["evidence"] | report["matches"][1]["evidence"])
