#!/usr/bin/env python
"""Typst → thuthesis LaTeX 转换入口。

用法：
    python tools/convert.py                # 转换 + 编译 + 报告
    python tools/convert.py --no-compile   # 只生成
    python tools/convert.py --check-template
    python tools/convert.py --check-typst
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from typ2thu.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
