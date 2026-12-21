from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from typ2thu import math_convert as mc
from typ2thu.errors import Diagnostics
from typ2thu.source import Source


def convert(src: str) -> str:
    diag = Diagnostics()
    source = Source(src, "<test>", diag)
    node = mc.parse_math(src, source, 0, diag)
    assert not diag.errors, [d.format() for d in diag.errors]
    return re.sub(r"\s+", " ", mc.to_latex(node)).strip()


class MathTest(unittest.TestCase):
    def test_scripts(self):
        self.assertEqual(convert("x_1^2"), "x_{1}^{2}")

    def test_frac(self):
        self.assertEqual(convert("frac(a,b)"), "\\frac{a}{b}")

    def test_typst_fraction_structure(self):
        self.assertEqual(convert("sqrt(k/m)"), r"\sqrt{\frac{k}{m}}")
        self.assertEqual(convert("a + (x+y)/t^2"), r"a + \frac{x + y}{t^{2}}")
        self.assertEqual(convert("k slash m"), "k / m")

    def test_sum(self):
        self.assertEqual(convert("sum_(i=1)^n x_i"), "\\sum_{i = 1}^{n} x_{i}")

    def test_cases(self):
        out = convert('cases(x & "if" x > 0, -x & "otherwise")')
        self.assertIn("\\begin{cases}", out)
        self.assertIn("\\text{if}", out)
        self.assertIn("\\\\", out)

    def test_matrix(self):
        out = convert("mat(1, 2; 3, 4)")
        self.assertIn("\\begin{pmatrix}", out)
        self.assertIn("1 & 2", out)

    def test_abs(self):
        self.assertEqual(convert("abs(x) <= epsilon"), "\\left|x\\right| \\leq \\epsilon")

    def test_aligned(self):
        out = convert("a &= b + c \\ d &= e")
        self.assertIn("\\begin{aligned}", out)

    def test_accents(self):
        self.assertIn("\\ddot{x}", convert("ddot(x)"))
        self.assertIn("\\hat{V}", convert("hat(V)"))

    def test_greek(self):
        out = convert("omega tau")
        self.assertIn("\\omega", out)
        self.assertIn("\\tau", out)

    def test_text(self):
        self.assertIn("\\text{if}", convert('"if"'))

    def test_math_fonts(self):
        self.assertIn("\\mathbb{R}", convert("bb(R)"))
        self.assertIn("\\mathcal{F}", convert("cal(F)"))
        self.assertIn("\\boldsymbol{\\Phi}", convert("bold(Phi)"))

    def test_unicode_math(self):
        self.assertIn("\\alpha", convert("α"))
        self.assertIn("\\infty", convert("∞"))


if __name__ == "__main__":
    unittest.main()
