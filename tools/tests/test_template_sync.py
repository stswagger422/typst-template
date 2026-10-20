from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from typ2thu.errors import Diagnostics
from typ2thu.template_sync import check_sync_state, sync_template


class TemplateSyncTest(unittest.TestCase):
    def test_bootstrap_and_update(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            source = td / "src"
            target = td / "out"
            source.mkdir()
            (source / "thuthesis.cls").write_text(
                "\\ProvidesClass{thuthesis}[2026/05/26 7.7.1 Tsinghua]\n",
                encoding="utf-8")
            (source / "thuthesis-numeric.bst").write_text("bst v1", encoding="utf-8")
            (source / "thu-fig-logo.pdf").write_bytes(b"%PDF-1.4 logo")
            (source / "thusetup.tex").write_text("setup v1", encoding="utf-8")

            diag = Diagnostics()
            first = sync_template(source, target, diag)
            self.assertTrue(first.bootstrapped)
            self.assertIn("thuthesis.cls", first.copied)
            self.assertTrue((target / "thu-fig-logo.pdf").exists())
            self.assertTrue((target / "thusetup.tex").exists())
            self.assertEqual(first.version_after, "7.7.1")
            self.assertFalse(diag.errors)

            # 模拟模板升级
            (source / "thuthesis.cls").write_text(
                "\\ProvidesClass{thuthesis}[2026/06/01 7.8.0 Tsinghua]\n",
                encoding="utf-8")
            (source / "thuthesis-numeric.bst").write_text("bst v2", encoding="utf-8")
            (source / "thusetup.tex").write_text("setup v2", encoding="utf-8")

            state = check_sync_state(source, target)
            self.assertIn("thuthesis.cls", state["outdated"])
            self.assertTrue(state["thusetup_differs"])

            diag2 = Diagnostics()
            second = sync_template(source, target, diag2)
            self.assertFalse(second.bootstrapped)
            self.assertEqual(second.version_before, "7.7.1")
            self.assertEqual(second.version_after, "7.8.0")
            self.assertIn("thuthesis.cls", second.updated)
            self.assertTrue(second.thusetup_differs)
            # 用户维护的 thusetup.tex 不被覆盖
            self.assertEqual((target / "thusetup.tex").read_text(encoding="utf-8"),
                             "setup v1")
            self.assertTrue(any("thusetup.tex" in d.message for d in diag2.warnings))

            # 再次同步应为无变化
            diag3 = Diagnostics()
            third = sync_template(source, target, diag3)
            self.assertFalse(third.updated)
            self.assertEqual(third.unchanged, 3)


if __name__ == "__main__":
    unittest.main()
