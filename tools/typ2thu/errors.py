"""诊断信息模型：转换过程中的错误、警告与提示。"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class Diagnostic:
    severity: Severity
    message: str
    file: str | None = None
    line: int | None = None
    code: str | None = None

    def location(self) -> str:
        if self.file and self.line:
            return f"{self.file}:{self.line}"
        if self.file:
            return self.file
        return ""

    def format(self) -> str:
        loc = self.location()
        prefix = f"{loc}: " if loc else ""
        return f"{prefix}{self.severity.value}: {self.message}"


class Diagnostics:
    """收集诊断；解析器与生成器都向这里写。"""

    def __init__(self) -> None:
        self.items: list[Diagnostic] = []

    def add(self, severity: Severity, message: str, file: str | None = None,
            line: int | None = None, code: str | None = None) -> Diagnostic:
        diag = Diagnostic(severity, message, file, line, code)
        self.items.append(diag)
        return diag

    def error(self, message: str, file: str | None = None, line: int | None = None,
              code: str | None = None) -> Diagnostic:
        return self.add(Severity.ERROR, message, file, line, code)

    def warning(self, message: str, file: str | None = None, line: int | None = None,
                code: str | None = None) -> Diagnostic:
        return self.add(Severity.WARNING, message, file, line, code)

    def info(self, message: str, file: str | None = None, line: int | None = None,
             code: str | None = None) -> Diagnostic:
        return self.add(Severity.INFO, message, file, line, code)

    def extend(self, other: "Diagnostics") -> None:
        self.items.extend(other.items)

    @property
    def errors(self) -> list[Diagnostic]:
        return [d for d in self.items if d.severity is Severity.ERROR]

    @property
    def warnings(self) -> list[Diagnostic]:
        return [d for d in self.items if d.severity is Severity.WARNING]

    def has_errors(self) -> bool:
        return any(d.severity is Severity.ERROR for d in self.items)

    def counts(self) -> tuple[int, int, int]:
        e = sum(1 for d in self.items if d.severity is Severity.ERROR)
        w = sum(1 for d in self.items if d.severity is Severity.WARNING)
        i = len(self.items) - e - w
        return e, w, i
