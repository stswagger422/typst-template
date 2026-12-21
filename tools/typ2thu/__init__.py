"""Typst → thuthesis LaTeX 转换器。"""

from pathlib import Path

__version__ = (Path(__file__).resolve().parents[2] / "src" / "VERSION").read_text(encoding="utf-8").strip()
