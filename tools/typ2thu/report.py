"""conversion-report.md 生成。"""

from __future__ import annotations

import datetime as _dt
from pathlib import Path

from .compile import CompileResult
from .errors import Diagnostics, Severity
from .template_check import RequirementResult


def _table(rows: list[tuple[str, ...]], headers: tuple[str, ...]) -> list[str]:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in row) + " |")
    return out


def write_report(path: Path, diag: Diagnostics, compile_result: CompileResult | None,
                 template_results: list[RequirementResult] | None,
                 stats: dict, versions: dict, bib_notes: list[str],
                 notes: list[str]) -> None:
    e, w, i = diag.counts()
    lines = [
        "# Typst → thuthesis LaTeX 转换报告",
        "",
        f"- 生成时间：{_dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 转换器版本：{versions.get('tool', '?')}",
        f"- Typst：{versions.get('typst', '未检测')}",
        f"- thuthesis：{versions.get('thuthesis', '未检测')}",
    ]
    if versions.get("template_source"):
        lines.append(f"- 模板源：{versions['template_source']}")
    lines += [
        "",
        "## 概要",
        "",
        f"- 章节：{stats.get('chapters', 0)}",
        f"- 图：{stats.get('figures', 0)}；表：{stats.get('tables', 0)}；"
        f"公式：{stats.get('equations', 0)}；引用：{stats.get('citations', 0)}",
        f"- 诊断：错误 {e}，警告 {w}，提示 {i}",
    ]
    if compile_result is not None:
        lines.append(f"- 编译：{'成功' if compile_result.ok else '失败'}")
        if compile_result.pdf_path:
            lines.append(f"- PDF：{compile_result.pdf_path}")
    lines.append("")

    if compile_result is not None:
        lines.extend(["## 编译结果", ""])
        for step in compile_result.steps:
            lines.append(f"- {step}")
        lines.append("")
        if compile_result.errors:
            lines.append("### 编译错误")
            lines.append("")
            lines.extend(_table([(x,) for x in compile_result.errors], ("信息",)))
            lines.append("")
        if compile_result.warnings:
            lines.append("### 编译警告")
            lines.append("")
            lines.extend(_table([(x,) for x in compile_result.warnings], ("信息",)))
            lines.append("")

    errors = [d for d in diag.items if d.severity is Severity.ERROR]
    warnings = [d for d in diag.items if d.severity is Severity.WARNING]
    if errors:
        lines.extend(["## 转换错误", ""])
        lines.extend(_table(
            [(d.location() or "-", d.message) for d in errors],
            ("位置", "信息")))
        lines.append("")
    if warnings:
        lines.extend(["## 转换警告", ""])
        lines.extend(_table(
            [(d.location() or "-", d.message) for d in warnings],
            ("位置", "信息")))
        lines.append("")

    if template_results is not None:
        missing = [r for r in template_results if not r.ok]
        lines.extend(["## 模板兼容性", ""])
        if not missing:
            lines.append("所有用到的命令/环境都在 thuthesis.cls 或 thusetup.tex 中找到。")
        else:
            lines.extend(_table(
                [(r.requirement.kind, r.requirement.name, r.detail) for r in missing],
                ("类型", "名称", "处理建议")))
        lines.append("")

    if bib_notes:
        lines.extend(["## 文献字段兼容处理", ""])
        for note in bib_notes:
            lines.append(f"- {note}")
        lines.append("")

    if notes:
        lines.extend(["## 说明", ""])
        for note in notes:
            lines.append(f"- {note}")
        lines.append("")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
