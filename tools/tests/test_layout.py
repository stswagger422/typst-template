"""Compile the graduate example in isolation and check PDF page boundaries."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

try:
    import fitz
except ImportError:
    fitz = None


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(fitz and shutil.which("typst"), "requires Typst and PyMuPDF")
class LayoutTest(unittest.TestCase):
    def render(self, check=None, **options):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("main.typ", "thu-thesis.typ", "ref.bib"):
                shutil.copy(ROOT / name, root)
            for name in ("chapters", "matter", "src", "images"):
                shutil.copytree(ROOT / name, root / name)
            config = (ROOT / "metadata.typ").read_text(encoding="utf-8-sig")
            for key, flag in options.items():
                old = f"{key}: {str(not flag).lower()}"
                self.assertIn(old, config)
                config = config.replace(old, f"{key}: {str(flag).lower()}")
            (root / "metadata.typ").write_text(config, encoding="utf-8")
            subprocess.run(["typst", "compile", "main.typ"], cwd=root, check=True)
            with fitz.open(root / "main.pdf") as doc:
                if check:
                    check(doc)
                return ["".join(p.get_text().split()) for p in doc]

    def test_print_with_odd_front_matter(self):
        pages = self.render(双面打印=True, 插图清单=False)
        self.assertEqual(pages[1:8:2], [""] * 4)
        self.assertIn("关于学位论文使用授权的说明", pages[6])
        self.assertTrue(pages[8].startswith("摘要") and pages[8].endswith("I"))
        body = next(i for i, text in enumerate(pages) if text.startswith("第1章"))
        self.assertEqual(body % 2, 0)
        self.assertEqual(pages[body - 1], "")
        self.assertTrue(pages[body].endswith("1"))

    def test_blind_suppresses_personal_pages_and_spine(self):
        pages = self.render(盲审版本=True, 生成书脊=True)
        self.assertIn("匿名", pages[0])
        self.assertIn("Anonymous", pages[1])
        self.assertTrue(pages[2].startswith("摘要"))
        for token in ("Swagger", "SunZhe", "某某某", "关于学位论文使用授权的说明", "个人简历、在学期间"):
            self.assertNotIn(token, "".join(pages))

    def test_rendered_metrics_and_numbering(self):
        def check(doc):
            def spans(page):
                return [span for block in page.get_text("dict")["blocks"]
                        for line in block.get("lines", []) for span in line["spans"]]

            def baselines(page, size):
                return sorted({round(span["origin"][1], 2) for span in spans(page)
                               if abs(span["size"] - size) < 0.01 and span["text"].strip()})

            for page in doc:
                self.assertAlmostEqual(page.rect.width, 210 * 72 / 25.4, delta=0.1)
                self.assertAlmostEqual(page.rect.height, 297 * 72 / 25.4, delta=0.1)
            abstract = doc[4]
            header = abstract.get_text("words")[0]
            rule = abstract.get_drawings()[0]["rect"]
            self.assertGreater(rule.y0, header[3])
            self.assertAlmostEqual(rule.x0, 30 * 72 / 25.4, delta=0.1)
            self.assertAlmostEqual(rule.x1, abstract.rect.width - rule.x0, delta=0.1)
            self.assertAlmostEqual(header[1], 22 * 72 / 25.4, delta=1.5)
            self.assertAlmostEqual(abstract.rect.height - spans(abstract)[-1]["origin"][1],
                                   22 * 72 / 25.4, delta=1)
            for page in (abstract, doc[6], doc[10]):
                ys = baselines(page, 12)
                self.assertTrue(any(abs(b - a - 20) < 0.1 for a, b in zip(ys, ys[1:])))
            refs = next(p for p in doc if p.get_text().startswith("参考文献"))
            ys = baselines(refs, 10.5)
            self.assertAlmostEqual(ys[2] - ys[1], 16, delta=0.1)
            self.assertAlmostEqual(ys[3] - ys[2], 19, delta=0.1)
            self.assertIn("et al.", refs.get_text())
            self.assertTrue(any("CambriaMath" in span["font"] and span["size"] == 12
                                for p in doc for span in spans(p)))

        pages = self.render(check=check)
        self.assertIn("DoctorofPhilosophy", pages[1])
        self.assertIn("附录A", pages[6])
        self.assertIn("图1.1", pages[7])
        self.assertIn("表1.1", pages[8])
        self.assertIn("式(2.1)", "".join(pages))

    def test_combined_lists_and_spine(self):
        pages = self.render(合并图表清单=True, 符号表=False, 生成书脊=True)
        self.assertIn("某某某", pages[1])
        listing = next(p for p in pages if p.startswith("插图和附表清单"))
        self.assertLess(listing.index("图1.1"), listing.index("表1.1"))
        self.assertNotIn("符号和缩略语说明", "".join(pages))
