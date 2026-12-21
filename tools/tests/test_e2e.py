from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from typ2thu.cli import main as cli_main


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "project"
THU_SOURCE = (Path(__file__).resolve().parents[1]
              / "template" / "thuthesis-v7.7.1")


def toml_path(p: Path) -> str:
    return '"' + str(p).replace("\\", "/") + '"'


@unittest.skipUnless((THU_SOURCE / "thuthesis.cls").exists(),
                     "本机没有 thuthesis-v7.7.1 模板源")
class EndToEndTest(unittest.TestCase):
    def test_split_matter_blind(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            project = work / "project"
            shutil.copytree(FIXTURE, project)
            meta = project / "metadata.typ"
            settings, contents = meta.read_text(encoding="utf-8").split("#let 摘要 =", 1)
            meta.write_text(settings.replace("盲审版本: false", "盲审版本: true, 生成书脊: true"), encoding="utf-8")
            (project / "matter").mkdir()
            (project / "matter/abstract.typ").write_text("#let 摘要 =" + contents, encoding="utf-8")
            main = project / "main.typ"
            main.write_text('#import "matter/abstract.typ": 摘要, 摘要_英, 致谢, 简历和成果\n'
                            + main.read_text(encoding="utf-8"), encoding="utf-8")
            cfg = work / "convert.toml"
            cfg.write_text('[paths]\ntypst_root = "project"\nthuthesis_root = "out"\n'
                           f'template_source = {toml_path(THU_SOURCE)}\n', encoding="utf-8")
            self.assertEqual(cli_main(["--config", str(cfg), "--no-compile"]), 0)
            out = work / "out"
            abstract = (out / "data/generated/abstract.tex").read_text(encoding="utf-8")
            self.assertIn("这是中文摘要", abstract)
            self.assertIn("English abstract", abstract)
            setup = (out / "thusetup-typst.tex").read_text(encoding="utf-8")
            self.assertNotIn("Zhang San", setup)
            self.assertNotIn("李四", setup)
            self.assertIn("Anonymous", setup)
            self.assertIn("include-spine = false", setup)
            main_tex = (out / "main-typst.tex").read_text(encoding="utf-8")
            for token in ("committee", "copyrightpage", "resume", "acknowledgements", "statement"):
                self.assertNotIn(token, main_tex)

    def test_graduate_options_and_equation_groups(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = Path(__file__).resolve().parents[2]
            for file in ("metadata.typ", "main.typ", "ref.bib"):
                shutil.copy(source / file, root)
            for folder in ("matter", "chapters", "images", "data"):
                shutil.copytree(source / folder, root / folder)
            path = root / "metadata.typ"
            settings = path.read_text(encoding="utf-8").replace('分隔符: "."', '分隔符: "-"')
            settings = settings.replace("公式清单: false", "公式清单: true")
            settings = settings.replace('引用样式: "上标"', '引用样式: "行内"')
            settings = settings.replace("附录图表入清单: false", "附录图表入清单: true")
            path.write_text(settings, encoding="utf-8")
            cfg = root / "convert.toml"
            cfg.write_text('[paths]\ntypst_root = "."\nthuthesis_root = "out"\n'
                           f'template_source = {toml_path(THU_SOURCE)}\n', encoding="utf-8")
            self.assertEqual(cli_main(["--config", str(cfg), "--no-compile", "--strict"]), 0)
            out = root / "out"
            setup = (out / "thusetup-typst.tex").read_text(encoding="utf-8")
            for option in ["cite-style = {inline}", "equation-number-separator = {-}",
                           "eqn-paren-style = {full}", "output = {electronic}"]:
                self.assertIn(option, setup)
            main = (out / "main-typst.tex").read_text(encoding="utf-8")
            self.assertIn("appendix-figure-in-lof=true", main)
            chapter = (out / "data/generated/chap02.tex").read_text(encoding="utf-8")
            for expected in [r"\begin{subequations}", r"\begin{aligned}",
                             r"\eqref{equation:component-y}", r"\addcontentsline{loe}"]:
                self.assertIn(expected, chapter)
            appendix = (out / "data/generated/appendix.tex").read_text(encoding="utf-8")
            self.assertIn(r"\ref{appref:app-guide}", appendix)
            self.assertIn(r"\label{appref:app-guide}", appendix)

    def test_convert_and_compile_with_sync(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            cfg = work / "convert.toml"
            cfg.write_text(
                "[paths]\n"
                f"typst_root = {toml_path(FIXTURE)}\n"
                'main = "main.typ"\n'
                'metadata = "metadata.typ"\n'
                'bib = "ref.bib"\n'
                f"thuthesis_root = {toml_path(work)}\n"
                f"template_source = {toml_path(THU_SOURCE)}\n"
                'profile = "no-profile.toml"\n'
                "\n[output]\n"
                'main = "main-typst.tex"\n'
                'thusetup = "thusetup-typst.tex"\n'
                'data_dir = "data/generated"\n'
                'figures_dir = "figures/generated"\n'
                'bib_target = "ref/refs-typst.bib"\n'
                f"report = {toml_path(work / 'conversion-report.md')}\n",
                encoding="utf-8",
            )
            code = cli_main(["--config", str(cfg)])
            self.assertEqual(code, 0, "转换或编译失败，见 conversion-report.md")
            self.assertTrue((work / "main-typst.pdf").exists())
            # 模板同步的产物
            self.assertTrue((work / "thuthesis.cls").exists())
            self.assertTrue((work / "thu-fig-logo.pdf").exists())
            self.assertTrue((work / "thusetup.tex").exists())
            chap = (work / "data/generated/chap01.tex").read_text(encoding="utf-8")
            self.assertIn("\\cite{AF2}", chap)
            self.assertIn("\\begin{figure}", chap)
            self.assertEqual(chap.count(r"\begin{subfigure}"), 4)
            self.assertIn(r"\begin{minipage}{0.8\linewidth}", chap)
            self.assertEqual(chap.count(r"\hspace{8pt}"), 2)
            self.assertIn(r"\par\vspace{6pt}", chap)
            self.assertIn(r"\includegraphics[width=0.75\linewidth]", chap)
            self.assertIn(r"\ref{fig:last}", chap)
            self.assertIn(r"\label{fig:last}", chap)
            aux = (work / "main-typst.aux").read_text(encoding="utf-8")
            self.assertRegex(aux, r"\\newlabel\{fig:last\}\{\{1\.2\(d\)\}")
            self.assertIn("\\begin{table}", chap)
            self.assertIn("\\begin{threeparttable}", chap)
            self.assertIn("\\begin{tablenotes}", chap)
            self.assertIn("\\begin{algorithm}", chap)
            self.assertIn("\\begin{theorem}", chap)


if __name__ == "__main__":
    unittest.main()
