"""命令行入口与转换流程编排。"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from . import __version__
from . import model as M
from . import typst_parser as tp
from .assets import collect_images, copy_images, rewrite_figure_paths
from .bib import write_normalized_bib
from .compile import compile_project
from .config import load_config
from .emit_latex import escape_latex, EmitContext, LabelRegistry, LatexEmitter
from .emit_meta import (
    is_blind, value_plain, _truthy,
    emit_abstract, emit_acknowledgements, emit_appendix, emit_chapter,
    emit_committee, emit_denotation, emit_main, emit_resume, emit_simple_env,
    emit_thusetup,
)
from .errors import Diagnostics, Severity
from .extensions import glossary, index_targets
from .profile import load_profile
from .report import write_report
from .template_check import check_requirements, scan_template
from .template_sync import check_sync_state, sync_template


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="convert",
        description="把 Typst 论文转换为 thuthesis LaTeX（受控子集）",
    )
    ap.add_argument("--version", action="version", version="%(prog)s " + __version__)
    ap.add_argument("--config", default=None,
                    help="配置文件路径（默认 tools/convert.toml）")
    ap.add_argument("--no-compile", action="store_true", help="只生成，不编译")
    ap.add_argument("--strict", action="store_true", help="有警告时也返回非零")
    ap.add_argument("--check-template", action="store_true",
                    help="只检查 thuthesis 模板兼容性，不写文件")
    ap.add_argument("--check-typst", action="store_true",
                    help="只编译 Typst 源文件，确认源码有效")
    ap.add_argument("--no-sync", action="store_true",
                    help="不自动同步 template_source 中的模板文件")
    ap.add_argument("--verbose", action="store_true", help="打印全部诊断")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg_path = Path(args.config) if args.config else (
        Path(__file__).resolve().parent.parent / "convert.toml")
    if not cfg_path.exists():
        print(f"找不到配置文件：{cfg_path}", file=sys.stderr)
        return 1
    cfg = load_config(cfg_path)
    diag = Diagnostics()
    profile = load_profile(cfg.profile_path)

    if args.check_typst:
        return _check_typst(cfg, diag, args.verbose)

    if args.check_template:
        return _check_template(cfg, diag, args.verbose)

    root = cfg.thuthesis_root
    if root is None:
        print("convert.toml 中未配置 paths.thuthesis_root", file=sys.stderr)
        return 1

    # ---------------------------------------------------------- 模板同步
    sync_result = None
    source = cfg.template_source
    if source and not args.no_sync:
        sync_result = sync_template(source, root, diag)
        if diag.has_errors():
            _print_diag(diag, args.verbose)
            return 1
    elif not root.exists():
        diag.error(f"thuthesis 项目不存在：{root}")
        _print_diag(diag, args.verbose)
        return 1

    # ---------------------------------------------------------- 解析源文件
    main_text = cfg.main_typ.read_text(encoding="utf-8")
    chapter_paths = tp.chapter_imports(main_text)
    if not chapter_paths:
        chapters_dir = cfg.typst_root / "chapters"
        chapter_paths = [
            p.relative_to(cfg.typst_root).as_posix()
            for p in sorted(chapters_dir.glob("*.typ"))
            if p.name != "_common.typ" and "#let main" in p.read_text(encoding="utf-8")
        ]
    if not chapter_paths:
        diag.error("没有找到任何章节文件（main.typ 的 import 或 chapters/*.typ）")

    metadata_text = cfg.metadata_typ.read_text(encoding="utf-8")
    settings, other = tp.parse_metadata(metadata_text, cfg.metadata_typ.name, diag, cfg.typst_root)

    appendix_source = cfg.metadata_typ
    # Only explicit, single-line matter imports are part of the source subset.
    for rel, names in re.findall(r'(?m)^[ \t]*#import[ \t]+"(matter/[\w-]+\.typ)"[ \t]*:[ \t]*([^\n]+)', main_text):
        matter_path = cfg.main_typ.parent / rel
        if not matter_path.is_file():
            diag.error(f"找不到前后置材料：{rel}")
            continue
        _, contents = tp.parse_metadata(matter_path.read_text(encoding="utf-8"), rel, diag, cfg.typst_root)
        for name in names.split("//")[0].split(","):
            name = name.strip()
            if name not in contents:
                diag.error(f"{rel} 中缺少内容定义：{name}")
                continue
            other[name] = contents[name]
            if name == "附录":
                appendix_source = matter_path

    if is_blind(settings):
        other = {k: v for k, v in other.items() if k in ("摘要", "摘要_英", "符号和缩略语", "附录")}
        for key in ("作者名", "导师", "作者_英", "导师_英"):
            settings[key] = tp.StringVal(value="Anonymous" if key.endswith("_英") else "匿名")
        for key in ("副导师", "副导师_英", "联合导师", "联合导师_英", "书脊作者", "指导小组名单", "公开评阅人名单", "答辩委员会名单"):
            settings.pop(key, None)

    chapters: list[tuple[Path, list]] = []
    for rel in chapter_paths:
        path = cfg.typst_root / rel
        if not path.exists():
            diag.error(f"章节文件不存在：{path}")
            continue
        blocks = tp.parse_chapter(path.read_text(encoding="utf-8"), rel, diag, cfg.typst_root)
        chapters.append((path, blocks))

    # ---------------------------------------------------------- 文献
    bib_keys: set[str] = set()
    bib_notes: list[str] = []
    bib_name = value_plain(settings.get("文献库"))
    bib_path = cfg.typst_root / bib_name if bib_name else cfg.bib_path
    if bib_path.is_file():
        bib_keys, bib_notes = write_normalized_bib(
            bib_path, root / cfg.out_bib_target)
    else:
        diag.warning(f"找不到文献库：{bib_path}")

    # ---------------------------------------------------------- 图片
    for path, blocks in chapters:
        imgs = collect_images(blocks)
        if imgs:
            mapping = copy_images(imgs, path, cfg.typst_root, root,
                                  cfg.out_figures_dir, diag)
            rewrite_figure_paths(blocks, mapping)
    appendix_content = other.get("附录")
    if appendix_content:
        imgs = collect_images(appendix_content.blocks)
        if imgs:
            mapping = copy_images(imgs, appendix_source, cfg.typst_root, root,
                                  cfg.out_figures_dir, diag)
            rewrite_figure_paths(appendix_content.blocks, mapping)

    # ---------------------------------------------------------- label 注册
    registry = LabelRegistry(diag)
    chapter_keys = [path.relative_to(cfg.typst_root).as_posix() for path, _ in chapters]
    for key, (_, blocks) in zip(chapter_keys, chapters):
        registry.collect(blocks, key, appendix=False)
    if appendix_content:
        registry.collect(appendix_content.blocks, "appendix", appendix=True)

    emitter = LatexEmitter(registry, diag, bib_keys)
    emitter.mode = "定稿" if is_blind(settings) else value_plain(settings.get("写作模式")) or "定稿"
    emitter.per_chapter = value_plain(settings.get("缩略语展开")) == "每章"
    terms_file = cfg.typst_root / "matter/terms.json"
    if terms_file.is_file():
        emitter.terms = json.loads(terms_file.read_text(encoding="utf-8-sig"))
    counts = defaultdict(int)
    for _, blocks in chapters:
        index_targets(blocks, emitter.positions, counts)
    if appendix_content:
        index_targets(appendix_content.blocks, emitter.positions, defaultdict(int, {1: 1000000}))
    emitter.list_equations = _truthy(settings.get("公式清单"), False)
    emitter.inline_citations = value_plain(settings.get("引用样式")) == "行内"

    # ---------------------------------------------------------- 生成文本
    data_dir = cfg.out_data_dir
    outputs: dict[str, str] = {}

    ctx_meta = EmitContext(chapter_key="metadata", bib_keys=bib_keys)
    outputs["thusetup"] = emit_thusetup(settings, profile, emitter, ctx_meta, diag)
    outputs["abstract"] = emit_abstract(settings, other, emitter, ctx_meta)
    if not is_blind(settings):
        outputs["committee"] = emit_committee(settings, profile)

    chapter_outputs: list[str] = []
    for idx, (path, blocks) in enumerate(chapters, start=1):
        name = f"chap{idx:02d}.tex"
        chapter_outputs.append(name)
        rel = path.relative_to(cfg.typst_root).as_posix()
        ctx = EmitContext(chapter_key=rel, bib_keys=bib_keys)
        outputs[name] = emit_chapter(rel, blocks, emitter, ctx)

    den = emit_denotation(other, profile, emitter, ctx_meta)
    if den:
        outputs["denotation"] = den
    app = emit_appendix(other, emitter,
                        EmitContext(chapter_key="appendix", appendix=True, bib_keys=bib_keys))
    if app:
        outputs["appendix"] = app
    ack = emit_acknowledgements(other, emitter, ctx_meta)
    if ack:
        outputs["acknowledgements"] = ack
    res = emit_resume(other, emitter, ctx_meta)
    if res:
        outputs["resume"] = res
    reviews = []
    for title in ("指导教师评语", "指导小组评语", "联合指导教师评语", "评审小组评语"):
        if title in other and other[title].blocks:
            com = emit_simple_env(other, title, "comments", emitter, ctx_meta)
            reviews.append(com.replace(r"\begin{comments}", r"\begin{comments}[name={" + title + "}]"))
    if reviews:
        outputs["comments"] = "\n".join(reviews)
    resolution = emit_simple_env(other, "答辩委员会决议书", "resolution", emitter, ctx_meta)
    if resolution:
        outputs["resolution"] = resolution

    if emitter.edits:
        outputs["edits"] = "\n".join([r"\chapter*{待办与修订汇总}\markboth{待办与修订汇总}{待办与修订汇总}", *emitter.edits])
    if emitter.used_terms:
        end = r"\end{denotation}"
        den = outputs.get("denotation", "\\begin{denotation}[3cm]\n" + end)
        outputs["denotation"] = den.replace(end, glossary(emitter, escape_latex) + "\n" + end)

    available = set(outputs.keys())
    bib_stem = Path(cfg.out_bib_target).with_suffix("").as_posix()
    outputs["main"] = emit_main(settings, profile, chapter_outputs, data_dir,
                                bib_stem, diag, available)

    # ---------------------------------------------------------- 模板检查
    cls_path = root / "thuthesis.cls"
    setup_path = root / "thusetup.tex"
    template_results = None
    caps = None
    if cls_path.exists():
        caps = scan_template(cls_path, setup_path)
        template_results = check_requirements(caps)
        _report_template_issues(template_results, outputs, diag)
    else:
        diag.error(f"找不到 thuthesis.cls：{cls_path}")

    # ---------------------------------------------------------- 写文件
    data_path = root / data_dir
    data_path.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        if name == "thusetup":
            target = root / cfg.out_thusetup
        elif name == "main":
            target = root / cfg.out_main
        else:
            fname = name if name.endswith(".tex") else name + ".tex"
            target = data_path / fname
        target.write_text(text, encoding="utf-8")
        if args.verbose:
            print(f"写入 {target}")

    # ---------------------------------------------------------- Typst 源码检查
    typst_version = _typst_version(cfg.typst_root)
    if args.check_typst:
        _run_typst_check(cfg, diag)

    # ---------------------------------------------------------- 编译
    compile_result = None
    if not args.no_compile:
        compile_result = compile_project(root, cfg.out_main, diag)

    # ---------------------------------------------------------- 报告
    stats = _stats(chapters, appendix_content, bib_keys)
    versions = {
        "tool": __version__,
        "typst": typst_version,
        "thuthesis": caps.version if caps else "未检测",
        "template_source": str(source) if source else "未配置",
    }
    notes = [
        "生成文件位于 latex-thesis/，其他位置的论文内容未被修改。",
        "LaTeX 每次全量重新生成；如需调整，请改 Typst 源文件或 thuthesis_profile.toml。",
    ]
    if sync_result is not None:
        if sync_result.bootstrapped:
            notes.append(
                f"已从模板源初始化 {root.name}（thuthesis {sync_result.source_version}）")
        elif sync_result.updated:
            notes.append(
                f"模板已更新：{sync_result.version_before} → {sync_result.version_after}，"
                f"更新 {len(sync_result.updated)} 个文件")
        if sync_result.thusetup_differs:
            notes.append(
                "模板源的 thusetup.tex 与目标目录不同；未自动覆盖，请手动比较宏包/宏定义。")
    report_path = cfg.path.parent / cfg.out_report
    write_report(report_path, diag, compile_result, template_results, stats,
                 versions, bib_notes, notes)

    _print_summary(diag, compile_result, report_path, args.verbose)
    if diag.has_errors():
        return 1
    if compile_result is not None and not compile_result.ok:
        return 1
    if args.strict and diag.warnings:
        return 1
    return 0


# ---------------------------------------------------------------- helpers ----

def _typst_version(root: Path) -> str:
    try:
        proc = subprocess.run(["typst", "--version"], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True,
                              encoding="utf-8", errors="replace", timeout=30)
        return (proc.stdout or "").strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return "未安装"


def _run_typst_check(cfg, diag: Diagnostics) -> None:
    try:
        rel_main = cfg.main_typ.relative_to(cfg.typst_root).as_posix()
        proc = subprocess.run(
            ["typst", "compile", rel_main, "-", "-f", "pdf"],
            cwd=str(cfg.typst_root), stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, text=True, encoding="utf-8",
            errors="replace", timeout=600)
        if proc.returncode != 0:
            diag.error("Typst 源文件编译失败：\n" + (proc.stderr or "")[-2000:])
        else:
            diag.info("Typst 源文件编译通过")
    except FileNotFoundError:
        diag.error("找不到 typst 命令")
    except subprocess.TimeoutExpired:
        diag.error("Typst 编译超时")


def _check_typst(cfg, diag: Diagnostics, verbose: bool) -> int:
    version = _typst_version(cfg.typst_root)
    print(f"Typst：{version}")
    _run_typst_check(cfg, diag)
    _print_diag(diag, verbose)
    if not diag.has_errors():
        print("Typst 源文件编译通过")
    return 1 if diag.has_errors() else 0


def _check_template(cfg, diag: Diagnostics, verbose: bool) -> int:
    source = cfg.template_source
    root = cfg.thuthesis_root
    scan_root = source if source and source.is_dir() else root
    if scan_root is None:
        print("convert.toml 中未配置 paths.thuthesis_root / template_source",
              file=sys.stderr)
        return 1
    cls_path = scan_root / "thuthesis.cls"
    if not cls_path.exists():
        print(f"找不到 thuthesis.cls：{cls_path}", file=sys.stderr)
        return 1
    caps = scan_template(cls_path, scan_root / "thusetup.tex")
    results = check_requirements(caps)
    print(f"检查模板：{scan_root}")
    print(f"thuthesis 版本：{caps.version}")
    print(f"已加载宏包：{', '.join(sorted(caps.packages))}")

    if source and root and root.exists():
        state = check_sync_state(source, root)
        print(f"目标副本：{root}（{state['target_version']}）")
        if state["missing"]:
            print(f"  缺失文件 {len(state['missing'])} 个：{', '.join(state['missing'])}")
        if state["outdated"]:
            print(f"  过期文件 {len(state['outdated'])} 个：{', '.join(state['outdated'])}")
        if not state["missing"] and not state["outdated"] and not state["thusetup_created"]:
            print("  模板文件已同步。")
        if state["thusetup_differs"]:
            print("  注意：模板源的 thusetup.tex 与目标不同；转换器不会覆盖它。")
    elif source and root and not root.exists():
        print(f"目标副本：{root}（尚未初始化，运行 convert.py 会自动创建）")

    missing = [r for r in results if not r.ok]
    if not missing:
        print("所有转换器需要的命令/环境都可用。")
        return 0
    print("\n缺失项：")
    for r in missing:
        print(f"  - [{r.requirement.kind}] {r.requirement.name}: {r.detail}")
    return 1


def _report_template_issues(results, outputs: dict[str, str], diag: Diagnostics) -> None:
    used_text = "\n".join(outputs.values())
    used_commands = set(re.findall(r"\\([A-Za-z]+)", used_text))
    used_envs = set(re.findall(r"\\begin\{([^}]+)\}", used_text))
    for r in results:
        if r.ok:
            continue
        name = r.requirement.name
        used = (name in used_commands if r.requirement.kind == "command"
                else name in used_envs)
        if used:
            diag.error(f"模板未定义 {r.requirement.kind} `{name}`：{r.detail}")


def _stats(chapters, appendix_content, bib_keys: set[str]) -> dict:
    stats = {"chapters": len(chapters), "figures": 0, "tables": 0,
             "equations": 0, "citations": 0}
    blocks_list = [b for _, blocks in chapters for b in blocks]
    if appendix_content:
        blocks_list.extend(appendix_content.blocks)
    for block in _walk_blocks(blocks_list):
        if isinstance(block, M.Figure):
            stats["figures"] += 1
        elif isinstance(block, M.Table):
            stats["tables"] += 1
        elif isinstance(block, M.SubEquations):
            stats["equations"] += len(block.rows)
        elif isinstance(block, M.Equation):
            stats["equations"] += 1
    for inl in _walk_inlines(blocks_list):
        if isinstance(inl, M.Citation):
            stats["citations"] += 1
        elif isinstance(inl, M.Reference) and inl.name in bib_keys:
            stats["citations"] += 1
    return stats


def _walk_blocks(blocks):
    for block in blocks:
        yield block
        if isinstance(block, (M.BulletList, M.EnumList)):
            for item in block.items:
                yield from _walk_blocks(item.blocks)
        if isinstance(block, M.Theorem):
            yield from _walk_blocks(block.content)
        if isinstance(block, M.Algorithm):
            for step in block.steps:
                yield from _walk_algorithm_steps(step)
        if hasattr(block, "blocks") and isinstance(getattr(block, "blocks"), list):
            yield from _walk_blocks(getattr(block, "blocks"))


def _walk_algorithm_steps(step):
    yield step
    for s in (step.then or []) + (step.otherwise or []):
        yield from _walk_algorithm_steps(s)


def _walk_inlines(blocks):
    for block in _walk_blocks(blocks):
        if isinstance(block, (M.Paragraph, M.Heading)):
            yield from _walk_inline_list(block.content)
        elif isinstance(block, (M.Figure, M.Table, M.Algorithm)):
            if isinstance(block, M.Figure):
                for panel in block.panels:
                    yield from _walk_inline_list(panel.caption)
            for attr in ("caption", "legend", "input", "output"):
                val = getattr(block, attr, None)
                if isinstance(val, list):
                    yield from _walk_inline_list(val)
        elif isinstance(block, M.TermList):
            for term, desc in block.items:
                yield from _walk_inline_list(term)
                yield from _walk_inline_list(desc)
        elif isinstance(block, M.Theorem) and block.title:
            yield from _walk_inline_list(block.title)


def _walk_inline_list(nodes):
    for node in nodes:
        yield node
        for attr in ("children", "content", "supplement"):
            val = getattr(node, attr, None)
            if isinstance(val, list):
                yield from _walk_inline_list(val)
        if hasattr(node, "blocks"):
            yield from _walk_inlines(getattr(node, "blocks"))


def _print_diag(diag: Diagnostics, verbose: bool) -> None:
    seen: set[str] = set()
    for d in diag.items:
        if not verbose and d.severity is Severity.INFO:
            continue
        line = d.format()
        if line in seen:
            continue
        seen.add(line)
        print(line, file=sys.stderr)


def _print_summary(diag: Diagnostics, compile_result, report_path: Path,
                   verbose: bool) -> None:
    e, w, _ = diag.counts()
    print(f"转换完成：错误 {e}，警告 {w}")
    if compile_result is not None:
        print("编译：成功" if compile_result.ok else "编译：失败")
        if compile_result.pdf_path:
            print(f"PDF：{compile_result.pdf_path}")
    print(f"报告：{report_path}")
    _print_diag(diag, verbose)
