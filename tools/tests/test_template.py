from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from typ2thu.template_check import check_requirements, scan_template


class TemplateCheckTest(unittest.TestCase):
    def test_version_and_missing_items(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            cls = td / "thuthesis.cls"
            cls.write_text(
                "\\ProvidesClass{thuthesis}[2024/03/29 7.5.0 Tsinghua University]\n"
                "\\newcommand{\\chapter}{}\n"
                "\\newenvironment{figure}{}{}\n"
                "\\RequirePackage{graphicx}\n",
                encoding="utf-8")
            setup = td / "thusetup.tex"
            setup.write_text("\\usepackage{amsmath}\n", encoding="utf-8")
            caps = scan_template(cls, setup)
            self.assertEqual(caps.version, "7.5.0")
            self.assertIn("amsmath", caps.packages)
            results = check_requirements(caps)
            missing = {r.requirement.name for r in results if not r.ok}
            # 模板没有加载 booktabs / algorithm，也没有定义定理环境
            self.assertIn("toprule", missing)
            self.assertIn("algorithm", missing)
            self.assertIn("theorem", missing)

    def test_comments_are_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            cls = td / "thuthesis.cls"
            cls.write_text("\\ProvidesClass{thuthesis}[2024/03/29 7.5.0]\n", encoding="utf-8")
            setup = td / "thusetup.tex"
            setup.write_text("\\usepackage{booktabs}\n% \\usepackage{biblatex}\n",
                             encoding="utf-8")
            caps = scan_template(cls, setup)
            self.assertIn("booktabs", caps.packages)
            self.assertNotIn("biblatex", caps.packages)


if __name__ == "__main__":
    unittest.main()
