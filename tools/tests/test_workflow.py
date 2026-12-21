"""Scientific writing, data tables and submission audit integration tests."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from thesis import check_bib, check_links, load_terms
from typ2thu.cli import main as convert
from typ2thu.data import load_table


def pages(path):
    with fitz.open(path) as pdf:
        return ["".join(p.get_text().split()) for p in pdf]


class DataTests(unittest.TestCase):
    def test_external_values_are_literal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root/"sample.csv").write_text('key,value\n"a,b",0.1234\n#x,5e-3\n', encoding="utf-8-sig")
            t = load_table(root,"sample.csv",0,3,1,1)
            self.assertEqual([c.content[0].text for c in t.rows[-1]], ["#x","0.005"])
            self.assertEqual(t.rows[1][0].content[0].text, "a,b")
            with self.assertRaises(ValueError):
                load_table(root,"../outside.csv",0,3,1,1)

    def test_audit_flags(self):
        issues = []
        check_links([dict(page=2,kind="table",key="tab",y=5),dict(page=3,kind="ref",key="tab",y=6),
                     dict(page=1,kind="figure",key="pic",y=5),
                     dict(kind="label",key="same"),dict(kind="label",key="same")],issues)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root/"matter").mkdir()
            (root/"matter/terms.json").write_text('{"symbols":{"a":{"symbol":"m"},"b":{"symbol":"m"}},"abbreviations":{}}')
            self.assertEqual(load_terms(root,[],issues),["a","b"])
            (root/"sample.bib").write_text("@article{a,doi={10.1/ABC}}\n@book{b,doi={https://doi.org/10.1/abc}}")
            check_bib(root/"sample.bib",issues)
        for word in ("未引用","首次引用","重复标签","重复定义","重复 DOI","字段"):
            self.assertIn(word, str(issues))


@unittest.skipUnless(shutil.which("typst"), "requires Typst")
class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        for file in ("main.typ","metadata.typ","thu-thesis.typ","ref.bib"):
            shutil.copy(ROOT/file,root)
        for folder in ("src","matter","images","chapters","data"):
            shutil.copytree(ROOT/folder,root/folder)
        path = root/"main.typ"
        path.write_text(path.read_text(encoding="utf-8-sig").replace(
            "#research", '#research\n#import "chapters/workbench.typ": main as workbench\n#workbench'), encoding="utf-8")
        path = root/"metadata.typ"
        path.write_text(path.read_text(encoding="utf-8").replace('缩略语展开: "全文"', '缩略语展开: "每章"')
                        .replace('写作模式: "定稿"', '写作模式: "修订"'), encoding="utf-8")
        path = root/"chapters/workbench.typ"
        path.write_text(path.read_text(encoding="utf-8").replace('results.csv','long.csv').replace(
            '本章与前文', '#refs(<ch-research>, <ch-workbench>)'),encoding="utf-8")
        (root/"data/long.csv").write_text("转速,振幅,耗时\n"+"".join(
            f"{i},0.1234,{i/100}\n" for i in range(100)),encoding="utf-8")

    def check_content(self, path):
        texts = pages(path)
        text = "".join(texts)
        for token in ["式（3.1）～（3.2）", "式（IC）", "算法3.1", "命题3.1", "定理4.1～4.2",
                      "图4.1(a)～(c)", "3.2×10", "12.35", "旧结论", "新结论", "待办与修订汇总",
                      "拉丁字母", "希腊字母", "第3～4章"]:
            self.assertIn(token,text,token)
        self.assertEqual(text.count("ActiveMagneticBearing"),3)
        continued = [t for t in texts if "续表4.2" in t]
        self.assertGreater(len(continued),1)
        self.assertTrue(all("转速振幅耗时" in t for t in continued))
        self.assertIn("99.000",continued[-1])
        self.assertIn("每次编译读取当前文件",continued[-1])
        self.assertEqual(text.count("每次编译读取当前文件"),1)
        with fitz.open(path) as doc:
            wide = [p.number for p in doc if p.rect.width > p.rect.height]
            self.assertTrue(wide)
            self.assertIn("恢复纵向",texts[max(wide)+1])

    def check_emphasis(self, path):
        # Both engines use SimSun synthetic bold for Chinese and native bold for Latin.
        with fitz.open(path) as doc:
            strokes = []
            fonts = set()
            for page in doc:
                for run in page.get_texttrace():
                    text = "".join(chr(c[0]) for c in run["chars"])
                    if run["type"] == 1:
                        strokes.append((text, run))
                    if "Boldtext" in "".join(text.split()):
                        fonts.add(run["font"])
            self.assertIn("TimesNewRomanPS-BoldMT", fonts)
            self.assertFalse(any("Boldtext" in "".join(t.split()) for t, _ in strokes))
            for token, size in (("加粗文本",12), ("希腊字母",12), ("参数名",11),
                                ("示例",11), ("输入：",12), ("输出：",12), ("算法",12)):
                stroke = next(run for t,run in strokes if token in t)
                self.assertEqual(stroke["font"], "SimSun")
                self.assertAlmostEqual(stroke["linewidth"], size * .03, delta=.005)
            text = "".join("".join(p.get_text().split()) for p in doc)
            toc = next(p for p in pages(path) if p.startswith("目录目录摘要"))
            self.assertRegex(toc, r"Abstract\.+II目录\.+III")
            self.assertIn("学术论文：", text)
            self.assertNotIn("学术论文:：", text)
            self.assertIn("“GraduateThesisWritingGuide(202605)”", text)
            self.assertIn("usingAlphaFold2", text)
            self.assertIn("BryantP,PozzatiG,ElofssonA.", text)

    def check_opening_chapters(self, path):
        from check_format import spans
        with fitz.open(path) as doc:
            def chapter(n):
                return [p for p in doc if "".join(p.get_text().split()).startswith(f"第{n}章")]

            first = chapter(1)
            urls = {item["uri"] for page in first for item in page.get_links() if "uri" in item}
            self.assertTrue({"https://typst.app/docs/reference/" + tail for tail in (
                "symbols/sym/", "model/figure/", "model/bibliography/#parameters-style"
            )} <= urls)
            illustration = next(p for p in first if "图注用于" in p.get_text())
            text = "".join(illustration.get_text().split())
            self.assertLess(text.index("图注用于"), text.index("更复杂的图片"))
            self.assertIn("两种方式添加的图片编号互通", text)
            code = next(s for s in spans(first[0]) if "metadata.typ" in s["text"])
            self.assertAlmostEqual(code["size"], 9.6, delta=.1)
            foot = next(s for s in spans(first[0]) if "正文和脚注" in s["text"])
            self.assertAlmostEqual(foot["origin"][0], 85, delta=.2)
            self.assertAlmostEqual(foot["origin"][1], 756.85, delta=.3)
            self.assertAlmostEqual(foot["size"], 9, delta=.1)

            second = chapter(2)
            self.assertIn("单边幅值\n谱。", next(p.get_text() for p in second if "展示双频" in p.get_text()))
            page = next(p for p in second if "信号由频率" in p.get_text())
            note = next(s for s in spans(page) if "信号由频率" in s["text"])
            self.assertAlmostEqual(note["size"], 10.5, delta=.1)
            self.assertAlmostEqual(note["origin"][0], 85, delta=.2)
            self.assertAlmostEqual(note["origin"][1], 269.2, delta=.5)

    def check_chapter_three(self, path):
        # Read actual PDF baselines: no dependence on page count or line wrapping.
        with fitz.open(path) as doc:
            chapter = [p for p in doc if "".join(p.get_text().split()).startswith("第3章")]
            self.assertTrue(chapter)
            spans = [(p.number, s) for p in chapter for block in p.get_text("dict")["blocks"]
                     for line in block.get("lines", []) for s in line["spans"] if s["text"].strip()]
            def first(token):
                return next((n, s) for n, s in spans if token in s["text"])
            def distance(a, b):
                self.assertEqual(a[0], b[0])
                return b[1]["origin"][1] - a[1]["origin"][1]

            self.assertAlmostEqual(distance(first("方程和符号"), first("用单自由度")), 26, delta=.25)
            numbers = [(n, s) for n, s in spans if s["origin"][0] > 460
                       and s["text"].strip() in ("3.1", "3.2")]
            self.assertEqual(len(numbers), 2)
            self.assertAlmostEqual(distance(*numbers), 26.4, delta=.3)
            for n, label in numbers:
                equation = [s for page,s in spans if page == n and "Math" in s["font"]
                            and abs(s["origin"][1] - label["origin"][1]) < .5]
                self.assertTrue(equation)
                for run in equation:
                    self.assertIn("CambriaMath", run["font"])
                    self.assertAlmostEqual(run["size"], 12, delta=.1)
            # 全角括号的字形宽度本身不足以判断压缩，需要检查实际字距。
            sample = next(p for p in chapter if "试算" in p.get_text())
            chars = [c for block in sample.get_text("rawdict")["blocks"]
                     for line in block.get("lines", []) for span in line["spans"]
                     for c in span["chars"]]
            text = "".join(c["c"] for c in chars)
            i = text.index("式（IC），")
            x = [c["origin"][0] for c in chars[i:i+6]]
            for start, end in ((0, 1), (1, 2), (4, 5)):
                self.assertAlmostEqual(x[end] - x[start], 12, delta=.15)
            self.assertAlmostEqual(x[5] - x[0], 48, delta=.15)
            self.assertTrue(any(link["from"].contains(fitz.Point(*chars[i+2]["origin"]))
                                for link in sample.get_links()))
            self.assertIn("计算步\n骤。", sample.get_text())
            steps = [first(s) for s in ("输入：", "输出：", "1:", "2:")]
            for _, run in steps:
                self.assertAlmostEqual(run["size"], 12, delta=.1)
            for a,b in zip(steps, steps[1:]):
                self.assertAlmostEqual(distance(a,b), 20, delta=.25)
            lines = [r for r in doc[steps[0][0]].get_drawings()
                     if r["rect"].width > 400 and r["rect"].height < 1
                     and steps[0][1]["origin"][1]-50 < r["rect"].y0 < steps[-1][1]["origin"][1]+20]
            self.assertEqual(len(lines), 3)
            table = doc[first("1200")[0]]
            rules = sorted((r["rect"] for r in table.get_drawings()
                            if abs((r["width"] or 0) - .36) < .01), key=lambda rect: rect.x0)
            self.assertEqual(len(rules), 2)
            self.assertAlmostEqual(rules[1].x0 - rules[0].x1, 12, delta=.1)
            self.assertAlmostEqual(rules[0].y0, rules[1].y0, delta=.1)
            mass = next((n,s) for n,s in spans if n==table.number and s["text"].strip()=="质量")
            self.assertAlmostEqual(distance(first("输入参数"),mass),22,delta=.2)
            middle = (first("输入参数")[1]["origin"][1] + mass[1]["origin"][1])/2
            self.assertAlmostEqual(next(s["origin"][1] for _,s in spans if s["text"]=="工况"),middle,delta=.25)
            note = first("注：数据由外部")[1]
            self.assertAlmostEqual(note["origin"][0],85,delta=.2)
            self.assertAlmostEqual(note["size"],10.5,delta=.1)
            for a,b in [("1200","1500"),("1000.000","2000.000")]:
                self.assertAlmostEqual(first(a)[1]["size"], 11, delta=.1)
                self.assertAlmostEqual(distance(first(a),first(b)),21.6,delta=.2)

    def test_draft_clean_export(self):
        cmd = [sys.executable,str(ROOT/"tools/thesis.py"),"--root",str(self.root)]
        subprocess.run(cmd+["--chapters","3,4"],check=True)
        out = self.root/"output"
        self.check_content(out/"thesis.pdf")
        self.check_emphasis(out/"thesis.pdf")
        self.check_opening_chapters(out/"thesis.pdf")
        self.check_chapter_three(out/"thesis.pdf")
        self.assertFalse((out/"chapter-01.pdf").exists())
        full = pages(out/"thesis.pdf")
        short = pages(out/"chapter-04.pdf")
        first = full.index(short[0])
        self.assertEqual(short,full[first:first+len(short)])
        report = (out/"audit.md").read_text(encoding="utf-8")
        self.assertIn("未完成 TODO 1 项",report)
        self.assertIn("未使用的符号与缩略语键名：无",report)
        self.assertEqual(subprocess.run(cmd+["--submit","--out","clean"]).returncode,1)
        clean = "".join(pages(self.root/"clean/thesis.pdf"))
        self.assertNotIn("复核实验参数",clean)
        self.assertNotIn("旧结论",clean)
        self.assertIn("新结论",clean)
        self.assertIn("未完成 TODO 1 项",(self.root/"clean/audit.md").read_text(encoding="utf-8"))
        subprocess.run(cmd+["--mode","草稿","--out","draft"],check=True)
        draft = "".join(pages(self.root/"draft/thesis.pdf"))
        self.assertIn("待办：复核实验参数",draft)
        self.assertIn("新结论",draft)

    @unittest.skipUnless(shutil.which("xelatex") and shutil.which("bibtex"),"requires TeX Live")
    def test_latex_export(self):
        cfg = self.root/"convert.toml"
        cfg.write_text((ROOT/"tools/convert.toml").read_text(encoding="utf-8")
                       .replace('root = ".."', 'root = "."')
                       .replace('"template/', '"' + (ROOT/"tools/template").as_posix() + '/')
                       .replace('"thuthesis_profile.toml"', '"' + (ROOT/"tools/thuthesis_profile.toml").as_posix() + '"'),
                       encoding="utf-8")
        target = self.root/"latex-thesis"
        target.mkdir()
        shutil.copy(ROOT/"tools/latex-thesis/thusetup.tex",target)
        self.assertEqual(convert(["--config",str(cfg),"--strict"]),0)
        self.check_content(target/"main-typst.pdf")
        self.check_emphasis(target/"main-typst.pdf")
        self.check_opening_chapters(target/"main-typst.pdf")
        self.check_chapter_three(target/"main-typst.pdf")
        log = (target/"main-typst.log").read_text(encoding="utf-8", errors="replace")
        self.assertNotIn("Undefined control sequence",log)
        self.assertNotIn("undefined references",log)
