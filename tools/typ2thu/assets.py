"""图片资源复制与格式检查。"""

from __future__ import annotations

import shutil
from pathlib import Path

from . import model as M
from .errors import Diagnostics


RASTER_OK = {".pdf", ".png", ".jpg", ".jpeg"}
RASTER_WARN = {".eps", ".bmp", ".gif", ".tif", ".tiff"}


def collect_images(blocks: list[M.Block]) -> list[tuple[str, int | None]]:
    out: list[tuple[str, int | None]] = []
    for block in blocks:
        if isinstance(block, M.Figure):
            out.extend((item.image, block.line) for item in block.panels or [block])
        elif isinstance(block, (M.BulletList, M.EnumList)):
            for item in block.items:
                out.extend(collect_images(item.blocks))
        elif isinstance(block, M.Landscape):
            out.extend(collect_images(block.blocks))
        elif isinstance(block, M.Theorem):
            out.extend(collect_images(block.content))
    return out


def resolve_image(path: str, chapter_file: Path, typst_root: Path) -> Path | None:
    p = Path(path.replace("\\", "/"))
    candidates = []
    if p.is_absolute():
        candidates.append(p)
    else:
        candidates.append(chapter_file.parent / p)
        candidates.append(typst_root / p)
    for c in candidates:
        if c.exists():
            return c
    return None


def copy_images(images: list[tuple[str, int | None]], chapter_file: Path,
                typst_root: Path, output_root: Path, figures_subdir: str,
                diag: Diagnostics) -> dict[str, str]:
    """复制图片，返回 原路径 → 输出中使用的相对路径。"""
    mapping: dict[str, str] = {}
    for path, line in images:
        if not path:
            diag.error("图片路径为空", str(chapter_file), line)
            continue
        src = resolve_image(path, chapter_file, typst_root)
        if src is None:
            diag.error(f"找不到图片 `{path}`（已尝试相对于章节文件和项目根目录）",
                       str(chapter_file), line)
            mapping[path] = path
            continue
        suffix = src.suffix.lower()
        if suffix == ".svg":
            diag.error(f"图片 `{path}` 是 SVG；XeLaTeX 需要额外宏包，"
                       "请导出为 PDF 或 PNG 后重新转换", str(chapter_file), line)
            mapping[path] = path
            continue
        if suffix in RASTER_WARN:
            diag.warning(f"图片 `{path}` 的格式 {suffix} 可能无法被 XeLaTeX 直接读取",
                         str(chapter_file), line)
        try:
            rel = src.resolve().relative_to(typst_root.resolve())
        except ValueError:
            rel = Path(src.name)
        target = output_root / figures_subdir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.stat().st_mtime < src.stat().st_mtime:
            shutil.copy2(src, target)
        mapping[path] = rel.as_posix()
    return mapping


def rewrite_figure_paths(blocks: list[M.Block], mapping: dict[str, str]) -> None:
    for block in blocks:
        if isinstance(block, M.Figure):
            for item in block.panels or [block]:
                item.image = mapping.get(item.image, item.image)
        elif isinstance(block, (M.BulletList, M.EnumList)):
            for item in block.items:
                rewrite_figure_paths(item.blocks, mapping)
        elif isinstance(block, M.Landscape):
            rewrite_figure_paths(block.blocks, mapping)
        elif isinstance(block, M.Theorem):
            rewrite_figure_paths(block.content, mapping)
