"""AST → thuthesis LaTeX。

只输出模板已有的命令/环境；模板未定义的构造由 template_check 报告。
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field, fields, replace

from . import model as M
from . import extensions as ext
from .errors import Diagnostics
from .math_convert import to_latex as math_to_latex
from .typst_parser import content_inlines


HEADER = "% ============================================================\n" \
         "% 本文件由 tools/convert.py 自动生成，请勿手工修改。\n" \
         "% 源文件：{source}\n" \
         "% ============================================================\n"


def escape_latex(text: str) -> str:
    out: list[str] = []
    for ch in text:
        if ch == "\\":
            out.append("\\textbackslash{}")
        elif ch in "&%$#_{}":
            out.append("\\" + ch)
        elif ch == "~":
            out.append("~")
        elif ch == "^":
            out.append("\\textasciicircum{}")
        else:
            out.append(ch)
    return "".join(out)


def escape_url(url: str) -> str:
    return (url.replace("\\", "/").replace("%", "\\%").replace("#", "\\#")
            .replace("&", "\\&"))


@dataclass
class LabelInfo:
    name: str
    kind: str
    latex: str
    level: int = 0
    appendix: bool = False
    display: str = ""


KIND_PREFIXES = {
    "chapter": ("chap", "chapter"),
    "section": ("sec", "section"),
    "figure": ("fig", "figure"),
    "table": ("tab", "table"),
    "equation": ("eq", "equation"),
    "algorithm": ("alg", "algorithm"),
    "theorem": ("thm", "theorem", "lem", "lemma", "def", "definition",
                "cor", "corollary", "rem", "remark", "prop", "proposition"),
}


class LabelRegistry:
    def __init__(self, diagnostics: Diagnostics):
        self.diag = diagnostics
        self.by_name: dict[str, LabelInfo] = {}
        self.used: set[str] = set()

    def register(self, name: str | None, kind: str, chapter_key: str,
                 level: int = 0, appendix: bool = False,
                 display: str = "") -> LabelInfo | None:
        if not name:
            return None
        if name in self.by_name:
            existing = self.by_name[name]
            self.diag.warning(f"重复的 label `{name}`，后一个引用将指向前一个", chapter_key)
            return existing
        latex = self.sanitize(name, kind, chapter_key)
        info = LabelInfo(name=name, kind=kind, latex=latex, level=level,
                         appendix=appendix, display=display)
        self.by_name[name] = info
        return info

    def sanitize(self, name: str, kind: str, chapter_key: str) -> str:
        if re.fullmatch(r"[A-Za-z0-9:._-]+", name):
            base = name
            prefixes = KIND_PREFIXES.get(kind, (kind,))
            if not any(base == p or base.startswith(p + ":") for p in prefixes):
                base = f"{kind}:{base}"
        else:
            digest = hashlib.sha1(f"{chapter_key}|{name}".encode("utf-8")).hexdigest()[:10]
            base = f"{kind}:t{digest}"
        candidate = base
        n = 2
        while candidate in self.used:
            candidate = f"{base}-{n}"
            n += 1
        self.used.add(candidate)
        return candidate

    def lookup(self, name: str) -> LabelInfo | None:
        return self.by_name.get(name)

    def collect(self, blocks: list[M.Block], chapter_key: str, appendix: bool = False) -> None:
        for block in blocks:
            if isinstance(block, M.Heading):
                kind = "chapter" if block.level == 1 else "section"
                self.register(block.label, kind, chapter_key, level=block.level,
                              appendix=appendix)
            elif isinstance(block, M.Landscape):
                self.collect(block.blocks, chapter_key, appendix)
            elif isinstance(block, M.Figure):
                self.register(block.label, "figure", chapter_key)
                for panel in block.panels:
                    self.register(panel.label, "figure", chapter_key)
            elif isinstance(block, M.Table):
                self.register(block.label, "table", chapter_key)
            elif isinstance(block, M.SubEquations):
                self.collect(block.rows, chapter_key, appendix)
            elif isinstance(block, M.AppendixReferences):
                if not appendix:
                    self.diag.error("apprefs 仅用于附录", chapter_key, block.line)
                for target, _ in block.entries:
                    self.register(target, "appref", chapter_key, appendix=True)
            elif isinstance(block, M.Equation):
                self.register(block.label, "equation", chapter_key)
            elif isinstance(block, M.Algorithm):
                self.register(block.label, "algorithm", chapter_key)
            elif isinstance(block, M.Theorem):
                self.register(block.label, block.kind, chapter_key)
                self.collect(block.content, chapter_key, appendix)
            elif isinstance(block, (M.BulletList, M.EnumList)):
                for item in block.items:
                    self.collect(item.blocks, chapter_key, appendix)


@dataclass
class EmitContext:
    chapter_key: str = ""
    appendix: bool = False
    bib_keys: set[str] = field(default_factory=set)
    in_resume: bool = False


class LatexEmitter:
    def __init__(self, registry: LabelRegistry, diagnostics: Diagnostics,
                 bib_keys: set[str] | None = None):
        self.registry = registry
        self.diag = diagnostics
        self.bib_keys = bib_keys or set()
        self.mode = "定稿"
        self.edits = []
        self.positions = {}
        self.terms = {}
        self.seen = set()
        self.used_terms = set()
        self.per_chapter = False
        self.list_equations = False
        self.inline_citations = False

    # ------------------------------------------------------------ blocks ----
    def emit_blocks(self, blocks: list[M.Block], ctx: EmitContext) -> str:
        parts: list[str] = []
        previous_display = False
        previous_heading = None
        for block in blocks:
            text = self.emit_block(block, ctx)
            if text:
                # ctex suppresses the next heading's before-skip when no paragraph
                # intervenes. Restore the larger of the adjacent paragraph skips.
                if previous_heading is not None and isinstance(block, M.Heading) and block.level > 1:
                    before = 24 if block.level == 2 else 12
                    after = 18 if previous_heading == 1 else 6
                    if before > after:
                        text = rf"\vspace{{{before-after}bp}}" + "\n" + text
                previous_heading = block.level if isinstance(block, M.Heading) else None
                # A blank paragraph before a display adds an empty baseline.
                display = isinstance(block, (M.Equation, M.SubEquations))
                if parts and display:
                    if previous_display:
                        # Use a 12 bp single-spaced line box between displays.
                        text = "\\begingroup\\baselineskip=14.4bp\\relax\n" + text.rstrip() + "\n\\endgroup"
                    parts[-1] += "\n" + text.rstrip()
                else:
                    parts.append(text.rstrip())
                previous_display = display
        return "\n\n".join(parts) + ("\n" if parts else "")

    def emit_block(self, block: M.Block, ctx: EmitContext) -> str:
        if isinstance(block, M.Heading):
            if block.level == 1 and self.per_chapter:
                self.seen.clear()
            return self.emit_heading(block, ctx)
        if isinstance(block, M.Paragraph):
            content = self.emit_inlines(block.content, ctx)
            return content if content.strip() else ""
        if isinstance(block, M.BulletList):
            return self.emit_list(block, ctx, "itemize")
        if isinstance(block, M.EnumList):
            return self.emit_list(block, ctx, "enumerate")
        if isinstance(block, M.TermList):
            return self.emit_term_list(block, ctx)
        if isinstance(block, M.Landscape):
            return "\\begin{landscape}\n" + self.emit_blocks(block.blocks, ctx) + "\\end{landscape}"
        if isinstance(block, M.SubEquations):
            return (r"\begin{subequations}" + "\n" + self.emit_blocks(block.rows, ctx)
                    + r"\end{subequations}")
        if isinstance(block, M.AppendixReferences):
            lines = [r"\section*{参考文献}", r"\begingroup\zihao{5}\setlength{\parindent}{0pt}"]
            for i, (target, body) in enumerate(block.entries, 1):
                info = self.registry.lookup(target)
                lines.extend([r"\par\vspace{3bp}\phantomsection",
                              r"\makeatletter\edef\@currentlabel{\thechapter." + str(i)
                              + r"}\makeatother\label{" + info.latex + "}",
                              r"\hangindent=1cm\makebox[1cm][l]{[\thechapter." + str(i)
                              + "]}" + self.emit_inlines(body, ctx)])
            return "\n".join(lines + [r"\par\endgroup"])
        if isinstance(block, M.Equation):
            return self.emit_equation(block, ctx)
        if isinstance(block, M.RawBlock):
            return "\\begin{verbatim}\n" + block.text + "\n\\end{verbatim}"
        if isinstance(block, M.Figure):
            return self.emit_figure(block, ctx)
        if isinstance(block, M.Table):
            return self.emit_table(block, ctx)
        if isinstance(block, M.Algorithm):
            return self.emit_algorithm(block, ctx)
        if isinstance(block, M.Theorem):
            return self.emit_theorem(block, ctx)
        if isinstance(block, M.PageBreak):
            return "\\clearpage"
        if isinstance(block, M.OpaqueBlock):
            return f"% [未转换] {escape_latex(block.reason)}: {escape_latex(block.text.strip()[:120])}"
        if hasattr(block, "blocks"):  # _BlockGroup 兜底
            return self.emit_blocks(getattr(block, "blocks"), ctx)
        return ""

    def emit_heading(self, block: M.Heading, ctx: EmitContext) -> str:
        body = self.emit_inlines(block.content, ctx)
        if not body.strip():
            self.diag.warning("标题内容为空（可能含未转换的占位内容）", None, block.line)
        cmds = {1: "chapter", 2: "section", 3: "subsection",
                4: "subsubsection", 5: "paragraph", 6: "subparagraph"}
        cmd = cmds.get(block.level, "subparagraph")
        star = "" if block.numbered else "*"
        label = ""
        if block.label:
            info = self.registry.lookup(block.label)
            if info:
                label = f"\n\\label{{{info.latex}}}"
        return f"\\{cmd}{star}{{{body}}}{label}"

    def emit_list(self, block: M.BulletList | M.EnumList, ctx: EmitContext,
                  env: str) -> str:
        lines = [f"\\begin{{{env}}}"]
        for item in block.items:
            body_blocks = self.emit_blocks(item.blocks, ctx).strip()
            if not body_blocks:
                continue
            lines.append("  \\item " + body_blocks.replace("\n\n", "\n\n  "))
        lines.append(f"\\end{{{env}}}")
        return "\n".join(lines)

    def emit_term_list(self, block: M.TermList, ctx: EmitContext) -> str:
        lines = ["\\begin{description}"]
        for term, desc in block.items:
            lines.append("  \\item[" + self.emit_inlines(term, ctx) + "] " +
                         self.emit_inlines(desc, ctx))
        lines.append("\\end{description}")
        return "\n".join(lines)

    def render_math(self, expr):
        def resolve(node):
            if isinstance(node, list):
                return [resolve(n) for n in node]
            if not isinstance(node, M.MathNode):
                return node
            if isinstance(node, M.MathCall) and node.name == "symbol":
                key = getattr(node.args[0], "text", "") if node.args else ""
                item = self.terms.get("symbols", {}).get(key)
                if not item:
                    self.diag.error("未知公式符号：" + key)
                    return M.MathText(text="?")
                self.used_terms.add(("symbol", key))
                return M.MathText(text=escape_latex(item["symbol"]))
            return replace(node, **{f.name: resolve(getattr(node, f.name)) for f in fields(node)})
        return math_to_latex(resolve(expr))

    def emit_equation(self, block: M.Equation, ctx: EmitContext) -> str:
        if block.math is None:
            return ""
        body = self.render_math(block.math)
        if not body.strip():
            return ""
        label = ""
        if block.label:
            info = self.registry.lookup(block.label)
            if info:
                label = f"\n  \\label{{{info.latex}}}"
        if not block.numbered:
            return "\\begin{equation*}\n" + body + "\n\\end{equation*}"
        if block.tag:
            label = r"\tag{" + escape_latex(block.tag) + "}" + label
        if self.list_equations:
            label += "\n  " + r"\addcontentsline{loe}{equation}{\protect\numberline{" + (escape_latex(block.tag) if block.tag else r"\theequation") + "}}"
        return "\\begin{equation}\n  " + body.replace("\n", "\n  ") + label + "\n\\end{equation}"

    def emit_figure(self, block: M.Figure, ctx: EmitContext) -> str:
        lines = ["\\begin{figure}[H]", "  \\centering"]
        if block.panels:
            lines.append(r"  \captionsetup[subfigure]{skip=2.8bp}")
            # Subcaption's built-in line box contributes 3.3 bp below the baseline.
            lines.append(r"  \captionsetup{skip=2.7bp}")
        if block.panels and (block.tracks or any(
                p.colspan != 1 or p.rowspan != 1 or p.height or p.align != "center"
                for p in block.panels)):
            lines.extend(ext.panel_grid(block, self, ctx, escape_url))
        elif block.panels:
            width = block.width or r"\linewidth"
            lines.extend([r"  \begin{minipage}{" + width + "}", r"    \raggedright"])
            gaps = ("-" + block.column_gap) * (block.columns - 1)
            cell = rf"\dimexpr(\linewidth{gaps})/{block.columns}\relax"
            for i, panel in enumerate(block.panels):
                if i:
                    if i % block.columns == 0:
                        lines.append(r"    \par\vspace{" + block.row_gap + "}")
                    else:
                        lines.append(r"    \hspace{" + block.column_gap + "}%")
                lines.extend([
                    r"    \begin{subfigure}[b]{" + cell + "}",
                    r"      \centering",
                    r"      \includegraphics[width=" + (panel.width or r"\linewidth")
                    + "]{" + escape_url(panel.image) + "}",
                    r"      \caption{" + self.emit_inlines(panel.caption, ctx).strip() + "}",
                ])
                info = self.registry.lookup(panel.label) if panel.label else None
                if info:
                    lines.append(r"      \label{" + info.latex + "}")
                lines.append(r"    \end{subfigure}%")
            lines.append(r"  \end{minipage}")
        else:
            opts = f"[width={block.width}]" if block.width else ""
            lines.append(f"  \\includegraphics{opts}{{{escape_url(block.image)}}}")
        caption = self.emit_inlines(block.caption, ctx).strip()
        if caption:
            lines.append("  \\caption{" + caption + "}")
        if block.label:
            info = self.registry.lookup(block.label)
            if info:
                lines.append("  \\label{" + info.latex + "}")
        if block.legend:
            legend = self.emit_inlines(block.legend, ctx).strip()
            if legend:
                width = block.width or r"\linewidth"
                skip = "3.7bp" if block.panels else "2.5bp"
                lines.extend([r"  \par\nointerlineskip\vspace{" + skip + "}",
                              r"  \begin{minipage}[t]{" + width + "}",
                              r"  \fontsize{10.5bp}{13.65bp}\selectfont\noindent " + legend,
                              r"  \end{minipage}"])
        lines.append("\\end{figure}")
        return "\n".join(lines)

    @staticmethod
    def table_spec(layout: M.TableLayout, aligns: list[str]) -> tuple[list[str], str, str]:
        """Map outer track widths to TeX content widths, excluding padding."""
        weight = sum(n for n, unit in layout.tracks if unit == "fr")
        flexible = sum(unit == "fr" for _, unit in layout.tracks)
        gap = layout.gap
        setup = [
            r"  \edef\thuTableWidth{\the\dimexpr " + layout.width + r"\relax}",
            r"  \setlength{\tabcolsep}{" + layout.pad_x + "}",
        ]
        if flexible:
            setup.append(r"  \renewcommand{\tabularxcolumn}[1]{m{#1}}")
        if any(unit == "%" for _, unit in layout.tracks):
            setup.append(r"  \setlength{\thuTrackWidth}{\dimexpr\thuTableWidth"
                         + ("-" + gap) * (len(layout.tracks) - 1) + r"\relax}")
        dirs = {"l": r"\raggedright", "c": r"\centering", "r": r"\raggedleft"}
        spec = []
        for (value, unit), align in zip(layout.tracks, aligns):
            if unit == "auto":
                spec.append(align)
                continue
            prefix = dirs[align] + r"\arraybackslash"
            if unit == "fr":
                scale = value * flexible / weight
                # X distributes content width. Weight both pads too, as Typst does.
                correction = 2 * (scale - 1)
                spec.append(rf">{{\hsize={scale:.8f}\hsize\advance\hsize by {correction:.8f}\tabcolsep"
                            + r"\linewidth=\hsize" + prefix + "}X")
            else:
                if unit == "%":
                    width = f"{value / 100:.8f}" + r"\thuTrackWidth"
                else:
                    width = f"{value:g}" + ("bp" if unit == "pt" else unit)
                spec.append(">{" + prefix + r"}m{\dimexpr " + width + r"-2\tabcolsep\relax}")
        columns = (r"!{\hspace{" + gap + "}}").join(spec)
        env = "tabularx" if flexible else "tabular"
        size = r"{\thuTableWidth}" if flexible else ""
        return setup, rf"  \begin{{{env}}}{size}{{{columns}}}", rf"  \end{{{env}}}"

    def emit_table(self, block: M.Table, ctx: EmitContext) -> str:
        ncols = max((sum(max(c.colspan, 1) for c in row) for row in block.rows),
                    default=1)
        aligns = block.aligns or []
        if len(aligns) < ncols:
            aligns = aligns + ["c"] * (ncols - len(aligns))
        spec = "".join(aligns[:ncols])
        setup, begin, end = [], r"  \begin{tabular}{" + spec + "}", r"  \end{tabular}"
        if block.layout:
            setup, begin, end = self.table_spec(block.layout, aligns)
        pad = block.layout.pad_y if block.layout else "3bp"
        setup.insert(0, r"  \thuTableStyle{" + pad + "}")
        note_pairs = []
        for entry in block.note or []:
            text = self.emit_inlines(entry.text, ctx).strip()
            if text:
                note_pairs.append((entry.marker, text))
        # Keep the title's leading space inside the box, including at page tops.
        lines = [r"\begingroup\intextsep=0pt", r"\begin{table}[H]", r"  \centering",
                 r"  \vskip 10.8bp", r"  \captionsetup{skip=3.1bp}"]
        lines.extend(setup)
        if note_pairs:
            lines.append("  \\begin{threeparttable}")
        caption = self.emit_inlines(block.caption, ctx).strip()
        if caption:
            lines.append("  \\caption{" + caption + "}")
        if block.label:
            info = self.registry.lookup(block.label)
            if info:
                lines.append("  \\label{" + info.latex + "}")
        lines.append(begin)
        lines.append("    \\toprule")
        rows = [[M.Cell(content=c.content, colspan=c.colspan, rowspan=c.rowspan)
                 for c in row] for row in block.rows]
        # 处理 tablem 的 ^ / < 合并标记：0 表示延续上一格
        for ridx, row in enumerate(rows):
            for cidx, cell in enumerate(row):
                if cell.colspan == 0 and cidx > 0:
                    anchor = cidx - 1
                    while anchor > 0 and row[anchor].colspan == 0:
                        anchor -= 1
                    row[anchor].colspan += 1
                if cell.rowspan == 0 and ridx > 0 and cidx < len(rows[ridx - 1]):
                    anchor = ridx - 1
                    while anchor > 0 and cidx < len(rows[anchor]) and rows[anchor][cidx].rowspan == 0:
                        anchor -= 1
                    if cidx < len(rows[anchor]):
                        rows[anchor][cidx].rowspan += 1
        row_start = data_start = len(lines)
        for ridx, row in enumerate(rows):
            cells: list[str] = []
            for cell in row:
                if cell.colspan == 0:
                    continue
                if cell.rowspan == 0:
                    cells.append("")
                    continue
                body = self.emit_inlines(cell.content, ctx).strip()
                if cell.colspan > 1:
                    body = f"\\multicolumn{{{cell.colspan}}}{{c}}{{{body}}}"
                if cell.rowspan > 1:
                    body = f"\\multirow{{{cell.rowspan}}}{{*}}{{{body}}}"
                cells.append(body)
            if not cells:
                continue
            lines.append("    " + " & ".join(cells) + " \\\\")
            for after, start, finish in block.rules:
                if ridx + 1 == after:
                    lines.append(rf"    \cmidrule(lr){{{start}-{finish}}}")
            if block.header_rows and ridx + 1 == block.header_rows:
                lines.append("    \\midrule")
                data_start = len(lines)
        if block.long:
            return ext.long_table(block, self, setup, begin, end, caption, note_pairs,
                                  lines[row_start:data_start], lines[data_start:], ncols)
        lines.append("    \\bottomrule")
        lines.append(end)
        if note_pairs:
            if note_pairs[0][0] is not None:
                # 字典形态 (a: [..], b: [..])：每条独立成条。使用 threeparttable 默认的
                # tablenotes 版式（上标标签内缩 0.8em，正文与续行 1.5em 起），与 Typst 侧一致。
                lines.append("    \\begin{tablenotes}")
                for marker, text in note_pairs:
                    lines.append(f"      \\item[{marker}] " + text)
                lines.append("    \\end{tablenotes}")
            else:
                # 内容形态：整体说明。版式与 Typst 侧保持一致：“注：”用正文字号顶格，
                # 注文悬挂缩进 2.5 字符（threeparttable 默认把标签排成上标并缩进 1.5em）。
                # 字号沿用 thuthesis 给 threeparttable 的默认值（五号）。
                lines.append("    \\begingroup")
                lines.append("      \\renewcommand{\\TPTnoteLabel}[1]{\\textnormal{#1}\\hfil}")
                lines.append("      \\renewcommand{\\TPTnoteSettings}{%")
                lines.append("        \\setlength\\leftmargin{2.5em}%")
                lines.append("        \\setlength\\labelwidth{2em}%")
                lines.append("        \\setlength\\labelsep{.5em}%")
                lines.append("        \\leftskip=0pt \\rightskip=0pt}")
                lines.append("      \\begin{tablenotes}")
                for marker, text in note_pairs:
                    lines.append("        \\item[注：] " + text)
                lines.append("      \\end{tablenotes}")
                lines.append("    \\endgroup")
            lines.append("  \\end{threeparttable}")
        lines.extend([r"\end{table}", r"\endgroup"])
        return "\n".join(lines)

    def emit_algorithm(self, block: M.Algorithm, ctx: EmitContext) -> str:
        lines = [r"\begin{algorithm}", r"  \normalsize"]
        caption = self.emit_inlines(block.caption, ctx).strip()
        lines.append("  \\caption{" + caption + "}")
        if block.label:
            info = self.registry.lookup(block.label)
            if info:
                lines.append("  \\label{" + info.latex + "}")
        lines.append("  \\begin{algorithmic}[1]")
        if block.input:
            lines.append("    \\REQUIRE " + self.emit_inlines(block.input, ctx).strip())
        if block.output:
            lines.append("    \\ENSURE " + self.emit_inlines(block.output, ctx).strip())
        lines.extend(self.emit_algorithm_steps(block.steps, ctx, 2))
        lines.append("  \\end{algorithmic}")
        lines.append("\\end{algorithm}")
        return "\n".join(lines)

    def emit_algorithm_steps(self, steps: list[M.AlgorithmStep], ctx: EmitContext,
                             indent: int) -> list[str]:
        pad = "    " * indent
        lines: list[str] = []
        for step in steps:
            content = self.emit_inlines(step.content, ctx).strip()
            if step.kind == "state":
                lines.append(pad + "\\STATE " + content)
            elif step.kind == "return":
                lines.append(pad + "\\STATE \\RETURN " + content)
            elif step.kind == "comment":
                lines.append(pad + "\\STATE \\COMMENT{" + content + "}")
            elif step.kind == "while":
                lines.append(pad + "\\WHILE{" + content + "}")
                lines.extend(self.emit_algorithm_steps(step.then, ctx, indent + 1))
                lines.append(pad + "\\ENDWHILE")
            elif step.kind == "if":
                lines.append(pad + "\\IF{" + content + "}")
                lines.extend(self.emit_algorithm_steps(step.then, ctx, indent + 1))
                if step.otherwise:
                    lines.append(pad + "\\ELSE")
                    lines.extend(self.emit_algorithm_steps(step.otherwise, ctx, indent + 1))
                lines.append(pad + "\\ENDIF")
            elif step.kind == "for":
                lines.append(pad + "\\FOR{" + content + "}")
                lines.extend(self.emit_algorithm_steps(step.then, ctx, indent + 1))
                lines.append(pad + "\\ENDFOR")
        return lines

    def emit_theorem(self, block: M.Theorem, ctx: EmitContext) -> str:
        env = block.kind
        title = ""
        if block.title:
            title = "[" + self.emit_inlines(block.title, ctx).strip() + "]"
        body = self.emit_blocks(block.content, ctx).strip()
        label = ""
        if block.label:
            info = self.registry.lookup(block.label)
            if info:
                label = f"\n\\label{{{info.latex}}}"
        if env == "proof":
            return f"\\begin{{proof}}\n{body}\n\\end{{proof}}{label}"
        return f"\\begin{{{env}}}{title}{label}\n{body}\n\\end{{{env}}}"

    # ----------------------------------------------------------- inlines ----
    def emit_inlines(self, inlines: list[M.Inline], ctx: EmitContext) -> str:
        out: list[str] = []
        i = 0
        while i < len(inlines):
            node = inlines[i]
            if isinstance(node, M.Text):
                out.append(escape_latex(node.text))
                i += 1
                continue
            if isinstance(node, (M.Reference, M.Citation)):
                if node.supplement:
                    out.append(self.emit_reference(node, ctx))
                    extra = self.emit_inlines(node.supplement, ctx)
                    if isinstance(node, M.Citation) or node.name in self.bib_keys:
                        out.append(r"\textsuperscript{" + extra + "}")
                    else:
                        out.append(" " + extra)
                    i += 1
                    continue
                if isinstance(node, M.Citation) and node.style != "cite":
                    out.append(self.emit_reference(node, ctx))
                    i += 1
                    continue
                # 合并连续的 @a @b
                keys: list[str] = []
                j = i
                while j < len(inlines):
                    n = inlines[j]
                    if isinstance(n, (M.Reference, M.Citation)) and n.supplement:
                        break
                    if isinstance(n, M.Text) and n.text.strip() == "":
                        j += 1
                        continue
                    if isinstance(n, M.Citation) and n.key and n.style == "cite":
                        keys.append(n.key)
                        j += 1
                        continue
                    if isinstance(n, M.Reference) and n.name in self.bib_keys:
                        keys.append(n.name)
                        j += 1
                        continue
                    break
                if keys:
                    out.append("\\cite{" + ",".join(keys) + "}")
                    i = j
                    continue
                out.append(self.emit_reference(node, ctx))
                i += 1
                continue
            out.append(self.emit_inline(node, ctx))
            i += 1
        return "".join(out)

    def emit_inline(self, node: M.Inline, ctx: EmitContext) -> str:
        if isinstance(node, M.Writing):
            return ext.writing(node, self, ctx, escape_latex)
        if isinstance(node, M.Strong):
            return "\\textbf{" + self.emit_inlines(node.children, ctx) + "}"
        if isinstance(node, M.Emph):
            return "\\emph{" + self.emit_inlines(node.children, ctx) + "}"
        if isinstance(node, M.RawInline):
            return "\\texttt{" + escape_latex(node.text) + "}"
        if isinstance(node, M.MathInline):
            return "$" + self.render_math(node.math) + "$"
        if isinstance(node, M.Footnote):
            body = self.blocks_to_inline(node.content, ctx)
            return "\\footnote{" + body + "}"
        if isinstance(node, M.Link):
            if not node.children:
                return r"\url{" + escape_url(node.url) + "}"
            return "\\href{" + escape_url(node.url) + "}{" + \
                   self.emit_inlines(node.children, ctx) + "}"
        if isinstance(node, M.Super):
            return "\\textsuperscript{" + self.emit_inlines(node.children, ctx) + "}"
        if isinstance(node, M.Sub):
            return "\\textsubscript{" + self.emit_inlines(node.children, ctx) + "}"
        if isinstance(node, M.LineBreak):
            return "\\newline "
        if isinstance(node, M.OpaqueInline):
            self.diag.warning(f"未转换的行内片段：{node.reason}", None, node.line)
            return ""
        return ""

    def blocks_to_inline(self, blocks: list[M.Block], ctx: EmitContext) -> str:
        parts: list[str] = []
        for b in blocks:
            if isinstance(b, M.Paragraph):
                parts.append(self.emit_inlines(b.content, ctx))
            elif isinstance(b, (M.BulletList, M.EnumList)):
                parts.append("；".join(
                    self.blocks_to_inline(item.blocks, ctx) for item in b.items))
            elif isinstance(b, M.RawBlock):
                parts.append("\\texttt{" + escape_latex(b.text) + "}")
            else:
                parts.append(self.emit_block(b, ctx))
        return "".join(parts)

    def emit_reference(self, node: M.Reference | M.Citation, ctx: EmitContext) -> str:
        if isinstance(node, M.Citation):
            if node.style == "inlinecite":
                return r"\inlinecite{" + node.key + "}"
            if node.style == "supercite":
                return r"\textsuperscript{\inlinecite{" + node.key + "}}"
            return "\\cite{" + node.key + "}"
        name = node.name
        if name in self.bib_keys:
            return "\\cite{" + name + "}"
        info = self.registry.lookup(name)
        if info is None:
            self.diag.error(f"未找到 label 或文献 key `{name}`", None, node.line)
            return "\\ref{" + _fallback_label(name) + "}"
        if info.kind == "appref":
            ref = r"[\ref{" + info.latex + "}]"
            return ref if self.inline_citations else r"\textsuperscript{" + ref + "}"
        if info.kind == "figure":
            return "图~\\ref{" + info.latex + "}"
        if info.kind == "table":
            return "表~\\ref{" + info.latex + "}"
        if info.kind == "equation":
            return "式~\\eqref{" + info.latex + "}"
        if info.kind == "algorithm":
            return "算法~\\ref{" + info.latex + "}"
        if info.kind in ("chapter", "section"):
            if info.kind == "chapter":
                if info.appendix:
                    return "附录~\\ref{" + info.latex + "}"
                return "第~\\ref{" + info.latex + "}~章"
            if info.appendix:
                return "附录~\\ref{" + info.latex + "}"
            return "第~\\ref{" + info.latex + "}~节"
        return ext.NAMES.get(info.kind, info.kind) + "~\\ref{" + info.latex + "}"


def _fallback_label(name: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9:._-]+", name):
        return name
    return "missing:" + hashlib.sha1(name.encode("utf-8")).hexdigest()[:10]
