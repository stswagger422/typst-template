"""thuthesis 模板文件同步与版本更新。

只管理模板的类/样式/字体文件；`thusetup.tex` 属于用户配置，首次复制后不再覆盖。
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .errors import Diagnostics


MANAGED_GLOBS = [
    "thuthesis.cls",
    "thuthesis-*.bst",
    "thuthesis-*.bbx",
    "thuthesis-*.cbx",
    "thu-fig-logo.pdf",
    "thu-text-logo.pdf",
    "tsinghua-name-bachelor.pdf",
]
MANIFEST = ".typst2thu-template.json"


@dataclass
class SyncResult:
    source: Path
    target: Path
    source_version: str = "unknown"
    version_before: str = "unknown"
    version_after: str = "unknown"
    bootstrapped: bool = False
    copied: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: int = 0
    thusetup_created: bool = False
    thusetup_differs: bool = False
    dry_run: bool = False

    @property
    def changed(self) -> bool:
        return bool(self.copied or self.updated or self.thusetup_created)


def read_version(cls_path: Path) -> str:
    if not cls_path.exists():
        return "unknown"
    text = cls_path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"\\ProvidesClass\{[^}]+\}\s*\[([^\]]*)\]", text)
    if not m:
        return "unknown"
    vm = re.search(r"v?(\d+\.\d+(?:\.\d+)?)", m.group(1))
    return vm.group(1) if vm else "unknown"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def managed_files(source: Path) -> list[Path]:
    seen: set[Path] = set()
    files: list[Path] = []
    for pattern in MANAGED_GLOBS:
        for p in sorted(source.glob(pattern)):
            if p.is_file() and p not in seen:
                seen.add(p)
                files.append(p)
    return files


def load_manifest(target: Path) -> dict:
    path = target / MANIFEST
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def sync_template(source: Path, target: Path, diag: Diagnostics,
                  dry_run: bool = False) -> SyncResult:
    result = SyncResult(source=source, target=target, dry_run=dry_run)
    if not source.is_dir():
        diag.error(f"模板源目录不存在：{source}")
        return result
    src_cls = source / "thuthesis.cls"
    if not src_cls.exists():
        diag.error(f"模板源缺少 thuthesis.cls：{source}")
        return result

    previous = load_manifest(target)
    result.source_version = read_version(src_cls)
    result.version_before = read_version(target / "thuthesis.cls")
    result.bootstrapped = result.version_before == "unknown"
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)

    for src in managed_files(source):
        rel = src.relative_to(source)
        dst = target / rel
        if not dst.exists():
            result.copied.append(rel.as_posix())
            if not dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        elif sha256(src) != sha256(dst):
            result.updated.append(rel.as_posix())
            if not dry_run:
                shutil.copy2(src, dst)
        else:
            result.unchanged += 1

    src_setup = source / "thusetup.tex"
    dst_setup = target / "thusetup.tex"
    setup_hash = sha256(src_setup) if src_setup.exists() else ""
    prev_hash = previous.get("thusetup_source_hash", "")
    if src_setup.exists():
        if not dst_setup.exists():
            result.thusetup_created = True
            if not dry_run:
                shutil.copy2(src_setup, dst_setup)
        elif prev_hash and prev_hash != setup_hash:
            # 模板源的 thusetup 自上次同步后有更新；不覆盖用户文件
            result.thusetup_differs = True

    result.version_after = read_version(target / "thuthesis.cls")
    if result.version_after == "unknown":
        result.version_after = result.source_version

    if result.bootstrapped:
        diag.info(f"已从模板源初始化 {target.name}（thuthesis {result.source_version}）")
    elif result.updated:
        diag.info(f"模板已更新：{result.version_before} → {result.version_after}，"
                  f"更新 {len(result.updated)} 个文件")
    elif result.source_version != result.version_before:
        diag.info(f"模板源版本 {result.source_version}，当前 {result.version_before}")
    if result.thusetup_differs:
        diag.warning(
            "模板源的 thusetup.tex 自上次同步后发生变化；转换器不会覆盖目标文件。"
            "请手动比较是否需要新增宏包/宏定义。")

    if not dry_run:
        manifest = {
            "source": str(source.resolve()),
            "source_version": result.source_version,
            "target_version": result.version_after,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
            "copied": result.copied,
            "updated": result.updated,
            "thusetup_created": result.thusetup_created,
            "thusetup_differs": result.thusetup_differs,
            "thusetup_source_hash": setup_hash,
        }
        (target / MANIFEST).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    return result


def check_sync_state(source: Path, target: Path) -> dict:
    """只读检查目标目录与模板源的差异。"""
    state = {
        "source_version": read_version(source / "thuthesis.cls"),
        "target_version": read_version(target / "thuthesis.cls"),
        "missing": [],
        "outdated": [],
        "ok": 0,
        "thusetup_created": False,
        "thusetup_differs": False,
    }
    if not source.is_dir():
        return state
    for src in managed_files(source):
        rel = src.relative_to(source)
        dst = target / rel
        if not dst.exists():
            state["missing"].append(rel.as_posix())
        elif sha256(src) != sha256(dst):
            state["outdated"].append(rel.as_posix())
        else:
            state["ok"] += 1
    src_setup = source / "thusetup.tex"
    dst_setup = target / "thusetup.tex"
    if src_setup.exists():
        if not dst_setup.exists():
            state["thusetup_created"] = True
        else:
            prev = load_manifest(target)
            prev_hash = prev.get("thusetup_source_hash", "")
            if prev_hash and prev_hash != sha256(src_setup):
                state["thusetup_differs"] = True
    return state
