"""Compile the graduate example in isolation and check PDF page boundaries."""
import shutil
import subprocess
import tempfile
import sys
import unittest
from pathlib import Path

try:
    import fitz
except ImportError:
    fitz = None


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))


@unittest.skipUnless(fitz and shutil.which("typst"), "requires Typst and PyMuPDF")
class LayoutTest(unittest.TestCase):
    def render(self, check=None, prepare=None, **options):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("main.typ", "thu-thesis.typ", "ref.bib"):
                shutil.copy(ROOT / name, root)
            for name in ("chapters", "matter", "src", "images", "data"):
                shutil.copytree(ROOT / name, root / name)
            config = (ROOT / "metadata.typ").read_text(encoding="utf-8-sig")
            for key, flag in options.items():
                old = f"{key}: {str(not flag).lower()}"
                self.assertIn(old, config)
                config = config.replace(old, f"{key}: {str(flag).lower()}")
            (root / "metadata.typ").write_text(config, encoding="utf-8")
            if prepare:
                prepare(root)
            subprocess.run(["typst", "compile", "main.typ"], cwd=root, check=True)
            with fitz.open(root / "main.pdf") as doc:
                if check:
                    check(doc)
                return ["".join(p.get_text().split()) for p in doc]

    def test_print_with_odd_front_matter(self):
        pages = self.render(双面打印=True)  # 示例目录两页，含图、表清单时前置材料共七页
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
            for page in (abstract, doc[6], next(p for p in doc if p.get_text().startswith("第1 章"))):
                ys = baselines(page, 12)
                self.assertTrue(any(abs(b - a - 20) < 0.1 for a, b in zip(ys, ys[1:])))
            refs = next(p for p in doc if p.get_text().startswith("参考文献"))
            ys = baselines(refs, 10.5)
            self.assertAlmostEqual(ys[2] - ys[1], 16, delta=0.1)
            self.assertAlmostEqual(ys[3] - ys[2], 19, delta=0.1)
            notation = next(p for p in doc if p.get_text().startswith("符号和缩略语说明"))
            rows = baselines(notation, 12)
            self.assertAlmostEqual(rows[1] - rows[0], 20, delta=.1)
            self.assertIn("et al.", refs.get_text())
            runs = spans(refs)
            offset = next(i for i, s in enumerate(runs) if s["text"] == "[1]")
            self.assertAlmostEqual(runs[offset+1]["origin"][0] - runs[offset]["origin"][0],
                                   72 / 2.54, delta=.1)
            from check_format import inspect
            _, issues = inspect(doc)
            self.assertEqual(issues, [])
            self.assertTrue(any("CambriaMath" in span["font"] and span["size"] == 12
                                for p in doc for span in spans(p)))

        pages = self.render(check=check)
        self.assertIn("DoctorofPhilosophy", pages[1])
        self.assertIn("附录A", pages[6])
        figures = next(p for p in pages if p.startswith("插图清单"))
        self.assertIn("图1.1", figures)
        self.assertEqual(figures.count("图2.1"), 1)
        self.assertNotIn("单边幅值谱", figures)
        chapter = "".join(p for p in pages if p.startswith("第2章"))
        for token in ("图2.1(a)", "图2.1(b)", "(a)时域波形", "(b)单边幅值谱"):
            self.assertIn(token, chapter)
        self.assertIn("表1.1", next(p for p in pages if p.startswith("附表清单")))
        self.assertIn("式（2.1）", "".join(pages))
        self.assertIn("式（2.3a）和式（2.3b）", chapter)
        self.assertIn("[2]专利示例", "".join(pages))
        self.assertIn("[A.1]", "".join(pages))

    def test_combined_lists_and_spine(self):
        pages = self.render(合并图表清单=True, 符号表=False, 生成书脊=True)
        self.assertIn("某某某", pages[1])
        listing = next(p for p in pages if p.startswith("插图和附表清单"))
        self.assertLess(listing.index("图1.1"), listing.index("表1.1"))
        self.assertNotIn("符号和缩略语说明", "".join(pages))

    def test_appendix_switch_and_advanced_options(self):
        def prepare(root):
            path = root / "metadata.typ"
            config = path.read_text(encoding="utf-8").replace('分隔符: "."', '分隔符: "-"')
            config = config.replace("联合导师: none", '联合导师: "王五 教授"')
            config = config.replace("联合导师_英: none", '联合导师_英: "Professor Wang"')
            config = config.replace('密级: ""', '密级: "内部"').replace("保密年限: 0", "保密年限: 3")
            config = config.replace('输出模式: "自动"', '输出模式: "打印"')
            path.write_text(config, encoding="utf-8")
            path = root / "matter/reviews.typ"
            path.write_text(path.read_text(encoding="utf-8").replace("指导小组评语 = []",
                            "指导小组评语 = [小组评语内容]"), encoding="utf-8")
            path = root / "matter/appendix.typ"
            path.write_text('#import "../thu-thesis.typ": tupian, biaoge\n#let 附录 = [\n'
                            '= 附录测试\n\n#tupian(body: "images/waveform.png", caption: [附录插图])\n'
                            '#biaoge(caption: [附录数据], body: [\n| A | B |\n|---|---|\n| 1 | 2 |\n])\n'
                            '$ a = b $ <equ>\n\n@equ\n]', encoding="utf-8")

        for include in (False, True):
            options = {"附录图表入清单": True} if include else {}
            pages = self.render(prepare=prepare, 公式清单=True, 合并图表清单=True, **options)
            self.assertIn("内部★3", pages[0])
            self.assertIn("联合指导教师", pages[0])
            self.assertIn("Co-supervisor", pages[2])
            lists = next(p for p in pages if p.startswith("插图和附表清单"))
            equations = next(p for p in pages if p.startswith("公式清单"))
            self.assertIn("式（2-3b）", equations)
            self.assertEqual("图A-1" in lists, include)
            self.assertEqual("表A-1" in lists, include)
            self.assertEqual("式（A-1）" in equations, include)
            self.assertIn("小组评语内容", "".join(pages))
            self.assertIn("式（A-1）", "".join(pages))

    def test_long_tables_titles_and_references(self):
        def prepare(root):
            path = root / "chapters/chapter1.typ"
            rows = "".join(f"| {i} | 数据{i} |\n" for i in range(90))
            body = ('#import "_common.typ": *\n#let main = [\n= 长标题测试\n== ' +
                    '节标题测试' * 9 + '\n#biaoge(width: 85%, columns: (1fr, 2fr), align: (left, right), caption: [跨页数据], note: (a: [末页表注],), body: [\n'
                    '| 序号 | 试验数据 |\n| --- | --- |\n' + rows + '])\n'
                    '#tupian(body: "images/waveform.png", caption: [' + '长图题测试' * 18 + '])\n]')
            path.write_text(body, encoding="utf-8")
            path = root / "ref.bib"
            with path.open("a", encoding="utf-8") as f:
                for i in range(25):
                    f.write("\n@book{Test" + str(i) + ",author={张三},title={" +
                            "长文献名" * 22 + "},publisher={出版社},year={2026}}\n")
            path = root / "main.typ"
            path.write_text(path.read_text(encoding="utf-8").replace("full: false", "full: true"),
                            encoding="utf-8")
            path = root / "matter/abstract.typ"
            path.write_text("#let 摘要 = [" + "测试中文摘要内容。" * 95 +
                            "]\n#let 摘要_英 = [Example]", encoding="utf-8")

        def check(doc):
            from check_format import inspect, spans
            _, issues = inspect(doc, printing=True)
            self.assertFalse(issues, issues)
            caption_page = next(p for p in doc if p.get_images() and "长图题测试" in p.get_text())
            lines = sorted({s["origin"][1] for s in spans(caption_page)
                            if s["size"] == 11 and "长图题测试" in s["text"]})
            self.assertGreater(len(lines), 1)
            self.assertAlmostEqual(lines[1] - lines[0], 13.2, delta=.1)
            bottom = caption_page.get_image_info()[0]["bbox"][3]
            self.assertAlmostEqual(lines[0] - 8.8 - bottom, 6, delta=.1)
            page = next(p for p in doc if "试验数据" in p.get_text())
            ys = sorted({s["origin"][1] for s in spans(page) if s["size"] == 14})
            self.assertAlmostEqual(ys[1] - ys[0], 20, delta=.1)
            for page in doc:
                if "试验数据" in page.get_text():
                    self.assertTrue(all(y < 760 for _, y, _, _, word, *_ in page.get_text("words")
                                        if "数据" in word))

        pages = self.render(prepare=prepare, check=check, 双面打印=True)
        parts = [p for p in pages if "试验数据" in p]
        self.assertGreaterEqual(len(parts), 3)
        self.assertTrue(all("续表2.1" in p for p in parts[1:]))
        self.assertEqual(sum(p.count("末页表注") for p in parts), 1)
        self.assertIn("数据89", parts[-1])
        self.assertIn("末页表注", parts[-1])
        self.assertTrue(any("图2.1" + "长图题测试" * 18 in p for p in pages))
        refs = [p for p in pages if p.startswith("参考文献")]
        self.assertGreaterEqual(len(refs), 2)
        for page in refs[1:]:
            self.assertRegex(page, r"^参考文献\[\d+\]")

    def test_heading_and_paragraph_spacing(self):
        def prepare(root):
            path = root / "chapters/chapter1.typ"
            path.write_text("#let main = [\n= 格式测试\n甲段。\n\n乙段。\n\n"
                            "== 一级节\n丙段。\n\n=== 二级节\n丁段。\n\n"
                            "==== 三级节\n戊段。\n]", encoding="utf-8")

        def check(doc):
            from check_format import spans
            page = next(p for p in doc if "甲段" in p.get_text())
            items = {s["text"]: s for s in spans(page)}
            def baseline(key):
                return items[key]["origin"][1]

            # 单倍章标题首行基线对照 Word 固定页，正文半行框补 4 pt。
            self.assertAlmostEqual(baseline("格式测试"), 125.2, delta=.2)
            self.assertAlmostEqual(baseline("甲段。") - 13.6 - baseline("格式测试") - 3.2, 18, delta=.1)
            self.assertAlmostEqual(baseline("乙段。") - baseline("甲段。"), 20, delta=.1)
            for title, size, before, above, after in [
                ("一级节", 14, "乙段。", 24, "丙段。"),
                ("二级节", 13, "丙段。", 12, "丁段。"),
                ("三级节", 12, "丁段。", 12, "戊段。"),
            ]:
                self.assertEqual(items[title]["size"], size)
                self.assertAlmostEqual(baseline(title) - baseline(before), 20 + above, delta=.1)
                self.assertAlmostEqual(baseline(after) - baseline(title), 20 + 6, delta=.1)
        self.render(prepare=prepare, check=check)

    def test_word_202605_fixed_pages(self):
        def check(doc):
            from check_format import baselines, spans
            zh, en, committee, auth = [spans(doc[i]) for i in range(4)]
            for row, size, expected in [(zh, 26, 203), (en, 20, 179),
                                        (committee, 16, 125.2), (auth, 22, 143.2)]:
                self.assertAlmostEqual(baselines(row, size)[0], expected, delta=.4)
            for y in (464, 495, 526, 557, 661.5):
                self.assertIn(y, baselines(zh, 16))
            self.assertAlmostEqual(baselines(auth, 14)[0], 206.4, delta=.2)
            self.assertIn("其中包括但不限于", "".join(doc[3].get_text().split()))
            self.assertEqual(len(doc[3].get_drawings()), 4)
            statement = next(p for p in doc if "本人郑重声明" in p.get_text())
            self.assertIn("不包含涉及国家秘密", "".join(statement.get_text().split()))
            ys = baselines(spans(statement), 12)
            self.assertAlmostEqual(ys[0], 176.7, delta=.3)
            self.assertAlmostEqual(ys[1] - ys[0], 21, delta=.1)
        self.render(check=check)

    def test_engineering_cover_and_secret_statement(self):
        def prepare(root):
            path = root / "metadata.typ"
            s = path.read_text(encoding="utf-8").replace('学位类型: "学术"', '学位类型: "专业"')
            s = s.replace("工学博士", "工程博士").replace("Doctor of Philosophy", "Doctor of Engineering")
            s = s.replace('联合导师: none', '联合导师: "王某某 教授"').replace('密级: ""', '密级: "秘密"')
            path.write_text(s.replace("保密年限: 0", "保密年限: 3"), encoding="utf-8")

        def check(doc):
            from check_format import spans
            lines = spans(doc[0])
            self.assertTrue(any("联合指导教师" in x["text"] for x in lines))
            self.assertFalse(any(x["text"] == "师" for x in lines))
            self.assertIn("类别", "".join(doc[0].get_text().split()))
            self.assertNotIn("不包含涉及国家秘密", "".join("".join(p.get_text().split()) for p in doc))
            self.assertAlmostEqual(next(x["origin"][1] for x in lines if "联合指导" in x["text"]), 582.8, delta=.4)
        self.render(prepare=prepare, check=check)

    def test_numeric_ranges_and_bib_types(self):
        def prepare(root):
            with (root / "ref.bib").open("a", encoding="utf-8") as out:
                out.write("""
@book{book,author={张三},title={测试专著},location={北京},publisher={测试出版社},year={2024}}
@inproceedings{conf,author={Li, Li},title={Dynamics},booktitle={Proceedings of the Test Conference},location={London},publisher={Test Press},year={2022},pages={15--24}}
@phdthesis{thesis,author={李四},title={测试学位论文},school={清华大学},address={北京},year={2023}}
@patent{pat,author={王五},title={测试专利},number={CN000001},date={2021-03-01}}
@online{net,author={赵六},title={测试网页},url={https://example.org/},urldate={2026-05-01},date={2024-01-01}}
@report{rpt,author={孙七},title={测试报告},institution={测试研究院},location={北京},year={2023}}
@article{jour,author={孙七 and 王五 and 李四 and 赵六},title={测试论文},journaltitle={测试期刊},volume={20},number={5},pages={11--20},year={2023}}
""")
            path = root / "chapters/chapter1.typ"
            path.write_text('#import "_common.typ": *\n#let main = [\n= 引用测试\n'
                            '测试 @book @conf @thesis @pat @net @rpt @jour 。\n\n'
                            '再次 @book @conf @pat @net 。又见 @book[15-17] 和 '
                            '#inlinecite(<conf>, supplement: [29])。\n]', encoding="utf-8")

        pages = self.render(prepare=prepare)
        text = "".join(pages)
        for token in ("[1-2]", "[3-9]", "[3-4,6-7]", "[3]15-17", "[4]29",
                      "测试专著[M]", "Dynamics[C]", "测试学位论文[D].北京:清华大学",
                      "中国,CN000001[P]", "测试网页[EB/OL]", "测试报告[R].北京:测试研究院",
                      "测试论文[J]", "etal."):
            self.assertIn(token, text)

    def test_table_width_and_alignment(self):
        def prepare(root):
            source = ['#import "_common.typ": *', '#let main = [', '= 列宽测试']
            for opts in ('width: 80%, columns: (3cm, 1fr, 2fr)',
                         'columns: (20%, 30%, 50%)', 'width: 10cm',
                         'columns: (auto, 1fr, 2fr)', 'columns: (3cm, 4cm, 5cm)'):
                source.append('#biaoge(' + opts + ', column-gutter: 6pt, inset: (x: 4pt, y: 3pt), '
                              'align: (left, center, right), caption: [参数说明], body: [\n'
                              '| 参数 | 数值 | 说明 |\n| --- | --- | --- |\n'
                              '| 转速 | 3000 | 工作转速 |\n], note: [表注测试])\n')
            source.append(']')
            (root / "chapters/chapter1.typ").write_text("\n".join(source), encoding="utf-8")

        def check(doc):
            from check_format import spans
            cm = 72 / 2.54
            page = next(p for p in doc if "工作转速" in p.get_text())
            lines = [r["rect"] for r in page.get_drawings() if r["width"] == 1.5]
            self.assertEqual(len(lines), 10)
            for i, width in enumerate((12*cm, 15*cm, 10*cm, 15*cm, 12*cm+12)):
                rule = lines[i*2]
                self.assertAlmostEqual(rule.width - 1.5, width, delta=.1)
                middle = page.rect.width / 2
                left = middle - width / 2
                def cell(token):
                    return [s["bbox"] for s in spans(page) if token == s["text"] or (token == "表注测试" and token in s["text"])][i]
                # 根据题目实际首尾测量居中，并核实表序和表题之间正好一字。
                title = cell("参数说明")
                line = sorted((s for s in spans(page) if abs(s["bbox"][1] - title[1]) < 2
                               and s["size"] == 11), key=lambda s: s["origin"][0])
                self.assertEqual(line[0]["text"], "表")
                self.assertAlmostEqual((line[0]["bbox"][0] + title[2])/2, middle, delta=.2)
                self.assertAlmostEqual(title[0] - line[-2]["bbox"][2], 11, delta=.2)
                self.assertAlmostEqual(cell("转速")[0], left+4, delta=.2)
                self.assertAlmostEqual(cell("工作转速")[2], left+width-4, delta=.2)
                self.assertAlmostEqual(cell("表注测试")[0], left, delta=.2)
                if i == 0:
                    self.assertAlmostEqual(cell("3000")[0]+11, left+3*cm+6+(width-3*cm-12)/6, delta=.2)
        self.render(prepare=prepare, check=check)

    def test_strict_audit_rejects_bad_template_and_short_abstract(self):
        def prepare(root):
            path = root / "src/styles/document.typ"
            path.write_text(path.read_text(encoding="utf-8")
                            .replace('display-tag(object-number(here(), "equation", n, suffix: equation-suffix.get()))',
                                     'object-number(here(), "equation", n, suffix: equation-suffix.get())')
                            .replace('heading_helper(it, 字号.四号, 24pt, 6pt)', 'heading_helper(it, 字号.四号, 24pt, 10pt)'),
                            encoding="utf-8")
            meta = root / "metadata.typ"
            meta.write_text(meta.read_text(encoding="utf-8").replace("数学字体: auto", '数学字体: "Latin Modern Math"'),
                            encoding="utf-8")
            (root / "matter/abstract.typ").write_text("#let 摘要 = [短摘要]\n#let 摘要_英 = [Short abstract.]", encoding="utf-8")

        def check(doc):
            from check_format import inspect
            _, issues = inspect(doc)
            for token in ("中文摘要应为", "数学字体不符合", "未对齐版心右缘", "应为 26 pt"):
                self.assertIn(token, str(issues))
        self.render(prepare=prepare, check=check)

    def test_recto_spacers_and_all_chapter_headers(self):
        def check(doc):
            from check_format import inspect
            _, issues = inspect(doc, printing=True)
            self.assertEqual(issues, [])
            starts = [page for level, title, page in doc.get_toc()
                      if level == 1 and title.strip() in ("简要教程","标题示例","工科论文写作示例")]
            self.assertEqual(len(starts), 3)
            for page in starts:
                self.assertEqual(page % 2, 1)
            self.assertEqual(doc[starts[1]-2].get_text(), "")
        self.render(prepare=None, check=check, 双面打印=True, 右页起章=True)
