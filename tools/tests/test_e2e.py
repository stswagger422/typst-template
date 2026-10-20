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
            self.assertIn("\\begin{table}", chap)
            self.assertIn("\\begin{algorithm}", chap)
            self.assertIn("\\begin{theorem}", chap)


if __name__ == "__main__":
    unittest.main()
