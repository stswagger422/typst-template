from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from typ2thu import typst_parser as tp
from typ2thu import model as M
from typ2thu.emit_latex import LabelRegistry
from typ2thu.errors import Diagnostics


PROJECT = Path(__file__).resolve().parent / "fixtures" / "project"


class ParserTest(unittest.TestCase):
    def test_chapter_order(self):
        text = (PROJECT / "main.typ").read_text(encoding="utf-8")
        self.assertEqual(tp.chapter_imports(text),
                         ["chapters/ch1.typ", "chapters/ch2.typ"])

    def test_metadata(self):
        diag = Diagnostics()
        text = (PROJECT / "metadata.typ").read_text(encoding="utf-8")
        settings, other = tp.parse_metadata(text, "metadata.typ", diag)
        self.assertFalse(diag.errors, [d.format() for d in diag.errors])
        self.assertIn("论文题目", settings)
        self.assertIn("摘要", other)
        self.assertIn("符号和缩略语", other)
        self.assertEqual(len(settings["关键词"].items), 2)

    def test_blocks(self):
        diag = Diagnostics()
        text = (PROJECT / "chapters/ch1.typ").read_text(encoding="utf-8")
        blocks = tp.parse_chapter(text, "chapters/ch1.typ", diag)
        self.assertFalse(diag.errors, [d.format() for d in diag.errors])
        kinds = [type(b) for b in blocks]
        self.assertIn(M.Heading, kinds)
        self.assertIn(M.Figure, kinds)
        self.assertIn(M.Table, kinds)
        self.assertIn(M.Algorithm, kinds)
        self.assertIn(M.Theorem, kinds)
        tables = [b for b in blocks if isinstance(b, M.Table)]
        self.assertTrue(tables)
        # 字典形态：每条附注带上标标签
        self.assertEqual([e.marker for e in tables[0].note], ["a", "b"])
        # 内容形态：整体说明
        self.assertIsNone(tables[1].note[0].marker)
        self.assertIsNone(tables[2].note, "原生 figure+table 无 note")
        headings = [b for b in blocks if isinstance(b, M.Heading)]
        self.assertEqual(headings[0].label, "chap:intro")
        self.assertEqual(headings[1].label, "sec:method")

    def test_invalid_table_layout(self):
        for option in ("columns: (1fr,)", "align: (left,)", "columns: (60%, 60%)",
                       "inset: -2pt", "column-gutter: -1em"):
            diag = Diagnostics()
            tp.parse_chapter("#let main = [\n#biaoge(" + option +
                             ", body: [\n| A | B |\n| --- | --- |\n| 1 | 2 |\n])\n]", "t.typ", diag)
            self.assertTrue(diag.errors, option)

    def test_invalid_panel_layout(self):
        for body in ('columns: 0, body: ((image: "a.png", caption: [A]),)',
                     'body: ((caption: [A]),)', 'body: ()'):
            diag = Diagnostics()
            tp.parse_chapter("#let main = [\n#tupian(" + body + ")\n]", "t.typ", diag)
            self.assertTrue(diag.errors)

    def test_layout_rules_are_warnings(self):
        diag = Diagnostics()
        text = '#let main = [\n  #set align(center)\n  #show "X": [Y]\n  正文\n]'
        tp.parse_chapter(text, "t.typ", diag)
        self.assertFalse(diag.errors, [d.format() for d in diag.errors])
        self.assertEqual(len(diag.warnings), 2)
        self.assertTrue(all("thuthesis" in d.message for d in diag.warnings))

    def test_labels(self):
        diag = Diagnostics()
        text = (PROJECT / "chapters/ch1.typ").read_text(encoding="utf-8")
        blocks = tp.parse_chapter(text, "chapters/ch1.typ", diag)
        registry = LabelRegistry(diag)
        registry.collect(blocks, "chapters/ch1.typ")
        for name in ["chap:intro", "sec:method", "fig:sample", "tab:sample",
                     "eq:sample", "alg:sample", "thm:sample"]:
            self.assertIsNotNone(registry.lookup(name), name)


if __name__ == "__main__":
    unittest.main()
