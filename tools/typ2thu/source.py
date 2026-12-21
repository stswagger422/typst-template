"""源文本与行号映射。"""

from __future__ import annotations

from .errors import Diagnostics


class Source:
    def __init__(self, text: str, filename: str, diagnostics: Diagnostics,
                 line_offset: int = 0, root=None):
        self.root = root
        self.text = text
        self.filename = filename
        self.diagnostics = diagnostics
        self.line_offset = line_offset
        self.line_starts = [0]
        for i, ch in enumerate(text):
            if ch == "\n":
                self.line_starts.append(i + 1)

    def _line_index(self, pos: int) -> int:
        lo, hi = 0, len(self.line_starts)
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if self.line_starts[mid] <= pos:
                lo = mid
            else:
                hi = mid
        return lo

    def line_of(self, pos: int) -> int:
        return self.line_offset + self._line_index(pos) + 1

    def line_start(self, pos: int) -> int:
        return self.line_starts[self._line_index(pos)]

    def line_end(self, pos: int) -> int:
        idx = self.text.find("\n", pos)
        return len(self.text) if idx < 0 else idx
