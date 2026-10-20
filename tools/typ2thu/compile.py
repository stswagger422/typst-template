"""LaTeX 编译驱动：xelatex → bibtex → xelatex ×2，并解析 log。"""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .errors import Diagnostics


@dataclass
class CompileResult:
    ok: bool = False
    steps: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    log_path: Path | None = None
    pdf_path: Path | None = None
    overfull: int = 0


def _run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True,
                              encoding="utf-8", errors="replace", timeout=600)
        return proc.returncode, proc.stdout or ""
    except FileNotFoundError:
        return 127, f"找不到命令：{cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, f"命令超时：{' '.join(cmd)}"


def compile_project(root: Path, main_name: str, diag: Diagnostics) -> CompileResult:
    result = CompileResult()
    main_path = root / main_name
    if not main_path.exists():
        diag.error(f"找不到主文件 {main_path}")
        return result
    if shutil.which("xelatex") is None:
        diag.error("找不到 xelatex，请确认 TeX Live 已加入 PATH")
        return result

    stem = main_path.stem
    commands = [
        ["xelatex", "-interaction=nonstopmode", "-file-line-error", main_name],
        ["bibtex", stem],
        ["xelatex", "-interaction=nonstopmode", "-file-line-error", main_name],
        ["xelatex", "-interaction=nonstopmode", "-file-line-error", main_name],
    ]
    for cmd in commands:
        code, output = _run(cmd, root)
        result.steps.append(f"{' '.join(cmd)} → exit {code}")
        if "Unable to open" in output and ".pdf" in output:
            result.errors.append(
                "无法写入 PDF：文件可能正在 PDF 阅读器中打开；请关闭后重试")
        if "fwrite: Invalid argument" in output:
            result.errors.append(
                "写入 PDF 失败（文件被占用或权限不足）；请关闭 PDF 阅读器后重试")
        if code not in (0, 1):  # 1 也是 LaTeX 报错但继续
            result.errors.append(f"{cmd[0]} 返回 {code}: {output[-500:]}")
        # bibtex 在 .aux 不存在时 returncode 可能非零，继续后续 xelatex
    log_path = root / f"{stem}.log"
    result.log_path = log_path
    pdf_path = root / f"{stem}.pdf"
    result.pdf_path = pdf_path if pdf_path.exists() else None
    if log_path.exists():
        _parse_log(log_path, result)
    result.ok = result.pdf_path is not None and not result.errors
    return result


def _parse_log(path: Path, result: CompileResult) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("! "):
            result.errors.append(line[2:].strip())
        elif "LaTeX Error" in line or "Package " in line and " Error" in line:
            result.errors.append(line.strip())
        elif re.search(r"LaTeX Warning: Reference `[^']+' on page .* undefined", line):
            result.warnings.append(line.strip())
        elif re.search(r"LaTeX Warning: Citation `[^']+' .* undefined", line):
            result.warnings.append(line.strip())
        elif "File `" in line and "not found" in line:
            result.errors.append(line.strip())
    result.overfull = len(re.findall(r"^Overfull \\hbox", text, re.M))
    if result.overfull:
        result.warnings.append(f"存在 {result.overfull} 处 Overfull \\hbox")
    # 去重并保留顺序
    for attr in ("errors", "warnings"):
        seen: set[str] = set()
        unique = []
        for item in getattr(result, attr):
            if item not in seen:
                seen.add(item)
                unique.append(item)
        setattr(result, attr, unique)
