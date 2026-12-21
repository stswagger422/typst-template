"""元信息、前置/后置内容与主文件的 LaTeX 生成。"""

from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path

from . import model as M
from .emit_latex import EmitContext, LatexEmitter, escape_latex
from .errors import Diagnostics
from .profile import Profile
from .typst_parser import (
    ArrayVal, CallVal, ContentVal, IdentVal, NumberVal, StringVal, Value,
    content_inlines,
)


HEADER = "% ============================================================\n" \
         "% 本文件由 tools/convert.py 自动生成，请勿手工修改。\n" \
         "% ============================================================\n"


# ------------------------------------------------------------ value utils ----

def value_plain(val: Value | None) -> str:
    if val is None:
        return ""
    if isinstance(val, StringVal):
        return val.value
    if isinstance(val, NumberVal):
        return (f"{val.value:g}" + val.unit)
    if isinstance(val, IdentVal):
        return "" if val.name in ("none", "auto") else val.name
    if isinstance(val, ContentVal):
        text = "".join(_plain_inline(x) for x in content_inlines(val))
        return text.strip()
    if isinstance(val, ArrayVal):
        return ", ".join(value_plain(x) for x in val.items)
    if isinstance(val, CallVal):
        if val.name in ("datetime.today", "datetime"):
            return _dt.date.today().isoformat()
    return ""


def _plain_inline(node: M.Inline) -> str:
    if isinstance(node, M.Text):
        return node.text
    if isinstance(node, (M.Strong, M.Emph)):
        return "".join(_plain_inline(x) for x in node.children)
    if isinstance(node, M.RawInline):
        return node.text
    return ""


def value_latex(val: Value | None, emitter: LatexEmitter, ctx: EmitContext) -> str:
    if val is None:
        return ""
    if isinstance(val, ContentVal):
        return emitter.emit_inlines(content_inlines(val), ctx).strip()
    if isinstance(val, ArrayVal):
        return ", ".join(value_latex(x, emitter, ctx) for x in val.items)
    return escape_latex(value_plain(val))


def as_items(val: Value | None) -> list[Value]:
    if isinstance(val, ArrayVal):
        return val.items
    if val is None:
        return []
    return [val]


# --------------------------------------------------------------- metadata ----

def split_supervisor(text: str, diag: Diagnostics) -> str:
    text = text.strip()
    if not text:
        return ""
    if text == "匿名":
        return text
    if "," in text or "，" in text:
        return text.replace("，", ",")
    parts = text.rsplit(None, 1)
    if len(parts) == 2:
        return f"{parts[0]}, {parts[1]}"
    diag.warning(f"导师字段 `{text}` 无法拆成“姓名, 职称”，已原样写入")
    return text


def emit_thusetup(settings: dict, profile: Profile, emitter: LatexEmitter,
                  ctx: EmitContext, diag: Diagnostics) -> str:
    d = profile.document
    fields: list[tuple[str, str]] = []

    mmap = profile.metadata_map.copy()
    if value_plain(settings.get("学位类型")) == "专业":
        mmap.update({"专业": "professional-field", "专业_英": "professional-field*"})

    def mapped(typst_key: str, transform=None, required: bool = False,
               skip_empty: bool = False):
        latex_key = mmap.get(typst_key)
        if not latex_key:
            return
        val = settings.get(typst_key)
        if val is None:
            if required:
                diag.warning(f"metadata.typ 缺少 `{typst_key}`，将输出空值")
            if not skip_empty:
                fields.append((latex_key, ""))
            return
        text = transform(val) if transform else value_latex(val, emitter, ctx)
        if not text and skip_empty:
            return
        # 即使为空也写入，覆盖 thusetup.tex 示例里的值
        fields.append((latex_key, text))

    if value_plain(settings.get("学位名称")) == "工程硕士" and value_plain(settings.get("学位类型")) == "专业":
        mmap["专业"] = "engineering-field"
    mapped("论文题目", required=True)
    mapped("论文题目_英")
    mapped("院系")
    mapped("专业")
    mapped("专业_英")
    mapped("作者名", required=True)
    mapped("作者_英")
    mapped("导师", lambda v: escape_latex(split_supervisor(value_plain(v), diag)),
           required=True)
    mapped("导师_英")
    mapped("副导师", lambda v: escape_latex(split_supervisor(value_plain(v), diag)))
    mapped("副导师_英")
    if value_plain(settings.get("联合导师")) and value_plain(settings.get("副导师")):
        diag.error("副导师和联合导师只能填写一位")
    co = value_plain(settings.get("联合导师"))
    fields.append(("co-supervisor", escape_latex(split_supervisor(co, diag))))
    fields.append(("co-supervisor*", escape_latex(value_plain(settings.get("联合导师_英")))))
    if value_plain(settings.get("密级")):
        fields.append(("secret-level", escape_latex(value_plain(settings["密级"]))))
        fields.append(("secret-year", escape_latex(value_plain(settings.get("保密年限")))))
    mapped("日期", lambda v: escape_latex(value_plain(v)), skip_empty=True)

    degree_category = value_plain(settings.get("学位名称")) or d.get("degree_category") or ""
    if not degree_category:
        diag.warning("thuthesis_profile.toml 未配置 degree_category")
    fields.append(("degree-category", escape_latex(degree_category)))
    degree_category_en = value_plain(settings.get("英文学位名")) or d.get("degree_category_en", "")
    if not degree_category_en:
        diag.warning("未找到 `英文学位名`，degree-category* 将为空")
    fields.append(("degree-category*", escape_latex(degree_category_en)))
    # 显式覆盖 thusetup.tex 示例中的书脊/副导师开关
    spine = _truthy(settings.get("生成书脊"), d.get("include_spine", False))
    fields.append(("include-spine", "true" if spine and not is_blind(settings) else "false"))
    if spine and not is_blind(settings):
        for key, field in (("论文题目_书脊", "spine-title"), ("书脊作者", "spine-author")):
            if value_plain(settings.get(key)):
                fields.append((field, escape_latex(value_plain(settings[key]))))
        size = value_plain(settings.get("书脊字号"))
        if not size:
            size = "15pt" if value_plain(settings.get("学位层次")) == "硕士" else "16pt"
        family = {"宋体": r"\songti", "黑体": r"\heiti", "仿宋": r"\fangsong", "楷体": r"\kaishu"}
        if re.fullmatch(r"\d+(\.\d+)?(pt|cm|mm|em)", size):
            fields.append(("spine-font", family.get(value_plain(settings.get("书脊字体")), r"\fangsong")
                           + r"\fontsize{" + size + r"}{20bp}\selectfont"))
    for key, field in (("图编号分隔符", "figure"), ("表编号分隔符", "table"), ("公式编号分隔符", "equation")):
        sep = value_plain(settings.get(key)) or "."
        if sep not in (".", "-"):
            diag.error(f"{key} 只能为 . 或 -")
        else:
            fields.append((field + "-number-separator", sep))
    mode = value_plain(settings.get("输出模式"))
    printing = mode == "打印" or (mode != "电子" and _truthy(settings.get("双面打印"), True))
    fields.extend([("output", "print" if printing else "electronic"),
                   ("eqn-paren-style", "full"),
                   ("cite-style", "inline" if value_plain(settings.get("引用样式")) == "行内" else "super"),
                   ("math-style", value_plain(settings.get("数学风格")) or "GB")])
    math_font = {"Latin Modern Math": "lm", "New Computer Modern Math": "newcm"}.get(
        value_plain(settings.get("数学字体")))
    if math_font:
        fields.append(("math-font", math_font))
    style = value_plain(settings.get("参考文献格式"))
    if style and "7714" not in style:
        diag.warning(
            f"Typst 文献样式 `{style}` 与 thuthesis 的 BibTeX 样式不一致，"
            "已沿用模板的 thuthesis-numeric")

    lines = [
        HEADER, r"\input{thusetup}", r"\usepackage{tabularx,xltabular,pdflscape,siunitx,xcolor,adjustbox}",
        r"\usepackage[normalem]{ulem}", r"\counterwithin{algorithm}{chapter}", r"\newlength{\thuTrackWidth}",
        r"\newlength{\thuAvailable}\newlength{\thuBottom}\newlength{\thuCropW}\newlength{\thuCropH}",
        r"\graphicspath{{figures/generated/}{figures/}}", "", r"\thusetup{",
    ]
    for i, (k, v) in enumerate(fields):
        comma = "," if i < len(fields) - 1 else ""
        if k == "include-spine":
            lines.append(f"  {k} = {v}{comma}")
        else:
            lines.append(f"  {k} = {{{v}}}{comma}")
    lines.append("}")
    if not math_font:
        lines.append(r"\IfFontExistsTF{Cambria Math}{\setmathfont{Cambria Math}}"
                     r"{\PackageWarning{typ2thu}{Cambria Math unavailable; check math font}}")
    lines.extend([
        r"\IfFontExistsTF{Consolas}{\setmonofont[Scale=0.8]{Consolas}}{}",
        r"\IfFontExistsTF{SimSun}{\setCJKfamilyfont{thuCode}{SimSun}\renewcommand{\CJKttdefault}{thuCode}}{}",
        r"\urlstyle{same}",
        r"\AtBeginDocument{\widowpenalty=10000\clubpenalty=10000}",
        r"\renewcommand{\algorithmicrequire}{\textbf{输入：}}",
        r"\renewcommand{\algorithmicensure}{\textbf{输出：}}",
        r"\makeatletter",
        # Align float-only pages at the top of the text area.
        r"\setlength{\@fptop}{0pt}\setlength{\@fpbot}{0pt plus 1fil}",
        r"\renewcommand{\ALC@linenosize}{\normalsize}",
        r"\let\thuOrigRuled\fs@ruled\newcommand{\thuAlgoRuled}{\thuOrigRuled%",
        r"  \def\@fs@pre{\hrule height.8bp\kern4.4bp}%",
        r"  \def\@fs@mid{\kern5.6bp\hrule height.4bp\kern6bp}%",
        r"  \def\@fs@post{\kern7bp\hrule height.4bp}}",
        r"\AtBeginEnvironment{algorithm}{\let\fs@ruled\thuAlgoRuled}",
        r"\newcommand{\thuTableStyle}[1]{%",
        r"  \def\thu@table@font{\fontsize{11bp}{15.6bp}\selectfont%",
        r"    \renewcommand{\arraystretch}{1}%",
        r"    \setbox\strutbox=\hbox{\vrule width0pt height\dimexpr11.1bp+#1\relax depth\dimexpr4.5bp+#1\relax}}%",
        r"  \thu@table@font\aboverulesep=0pt\belowrulesep=0pt}",
        r"\makeatother",
    ])
    return "\n".join(lines) + "\n"


def emit_abstract(settings: dict, other: dict, emitter: LatexEmitter,
                  ctx: EmitContext) -> str:
    parts = [HEADER]
    zh = other.get("摘要")
    en = other.get("摘要_英")
    kw = settings.get("关键词")
    kw_en = settings.get("关键词_英")

    parts.append("\\begin{abstract}")
    if zh:
        parts.append(emitter.emit_blocks(zh.blocks, ctx).rstrip())
    else:
        parts.append("% 警告：metadata.typ 中缺少 `摘要`")
    if kw:
        words = ", ".join(escape_latex(value_plain(x)) for x in as_items(kw))
        parts.append(f"\\thusetup{{keywords = {{{words}}}}}")
    parts.append("\\end{abstract}")
    parts.append("")
    parts.append("\\begin{abstract*}")
    if en:
        parts.append(emitter.emit_blocks(en.blocks, ctx).rstrip())
    else:
        parts.append("% 警告：metadata.typ 中缺少 `摘要_英`")
    if kw_en:
        words = ", ".join(escape_latex(value_plain(x)) for x in as_items(kw_en))
        parts.append(f"\\thusetup{{keywords* = {{{words}}}}}")
    parts.append("\\end{abstract*}")
    return "\n".join(parts) + "\n"


def _tabular_rows(items: list[Value], width: int) -> list[list[str]]:
    vals = [value_plain(x) for x in items]
    rows = []
    for i in range(0, len(vals), width):
        row = vals[i:i + width]
        if len(row) < width:
            row += [""] * (width - len(row))
        rows.append(row)
    return rows


def emit_committee(settings: dict, profile: Profile) -> str:
    latex = profile.latex
    cols = latex.get("committee_columns", ["3cm", "3cm", "9cm"])
    dcols = latex.get("defense_columns", ["2.75cm", "2.98cm", "4.63cm", "4.63cm"])
    name = latex.get("committee_name", "学位论文指导小组、公开评阅人和答辩委员会名单")

    if not as_items(settings.get("指导小组名单")):
        name = "学位论文公开评阅人和答辩委员会名单"

    def table(rows: list[list[str]], widths: list[str]) -> list[str]:
        spec = "".join(f"C{{{w}}}" for w in widths)
        out = ["  \\begin{center}", f"    \\begin{{tabular}}{{{spec}@{{}}}}"]
        for row in rows:
            out.append("      " + " & ".join(escape_latex(c) for c in row) + " \\\\")
        out.append("    \\end{tabular}")
        out.append("  \\end{center}")
        return out

    lines = [HEADER,
             f"\\begin{{committee}}[name={{{name}}}]",
             "",
             "  \\newcolumntype{C}[1]{@{}>{\\centering\\arraybackslash}p{#1}}",
             ""]
    groups = [
        ("指导小组名单", settings.get("指导小组名单"), 3, cols),
        ("公开评阅人名单", settings.get("公开评阅人名单"), 3, cols),
        ("答辩委员会名单", settings.get("答辩委员会名单"), 4, dcols),
    ]
    for title, val, width, widths in groups:
        if title == "指导小组名单" and not as_items(val):
            continue
        lines.append(f"  \\section*{{{title}}}")
        lines.append("")
        rows = _tabular_rows(as_items(val), width)
        if rows:
            lines.extend(table(rows, widths))
        elif title == "公开评阅人名单":
            lines.append(r"  \begin{center}无（全隐名评阅）\end{center}")
        else:
            lines.append("  % 名单为空")
        lines.append("")
    lines.append("\\end{committee}")
    return "\n".join(lines) + "\n"


def emit_denotation(other: dict, profile: Profile, emitter: LatexEmitter,
                    ctx: EmitContext) -> str | None:
    content = other.get("符号和缩略语")
    if not content:
        return None
    width = profile.latex.get("denotation_width", "3cm")
    lines = [HEADER, f"\\begin{{denotation}}[{width}]"]
    found = False
    for block in content.blocks:
        if isinstance(block, M.TermList):
            for term, desc in block.items:
                lines.append("  \\item[" + emitter.emit_inlines(term, ctx) + "] " +
                             emitter.emit_inlines(desc, ctx))
                found = True
        elif isinstance(block, M.Paragraph) and emitter.emit_inlines(block.content, ctx).strip():
            lines.append("  % 未识别为术语行：" + emitter.emit_inlines(block.content, ctx))
    lines.append("\\end{denotation}")
    if not found:
        return None
    return "\n".join(lines) + "\n"


def emit_acknowledgements(other: dict, emitter: LatexEmitter, ctx: EmitContext) -> str | None:
    content = other.get("致谢")
    if not content:
        return None
    return (HEADER + "\\begin{acknowledgements}\n" +
            emitter.emit_blocks(content.blocks, ctx).rstrip() +
            "\n\\end{acknowledgements}\n")


def emit_appendix(other: dict, emitter: LatexEmitter, ctx: EmitContext) -> str | None:
    content = other.get("附录")
    if not content:
        return None
    return HEADER + emitter.emit_blocks(content.blocks, ctx)


def emit_resume(other: dict, emitter: LatexEmitter, ctx: EmitContext) -> str | None:
    content = other.get("简历和成果")
    if not content:
        return None
    lines = [HEADER, "\\begin{resume}", ""]
    blocks = content.blocks
    i = 0
    numbered = re.compile(r"^\s*\d+[.、]\s*")
    while i < len(blocks):
        block = blocks[i]
        if isinstance(block, M.Heading):
            body = emitter.emit_inlines(block.content, ctx)
            # ThuThesis adds its own colon after the achievement category.
            if block.level > 2:
                body = body.rstrip().rstrip(":：")
            cmd = "\\section*" if block.level <= 2 else "\\subsection*"
            lines.append(f"{cmd}{{{body}}}")
            lines.append("")
        elif isinstance(block, M.EnumList):
            lines.append("  \\begin{achievements}")
            for item in block.items:
                body = emitter.blocks_to_inline(item.blocks, ctx).strip()
                if body:
                    lines.append("    \\item " + body)
            lines.append("  \\end{achievements}")
            lines.append("")
        elif isinstance(block, M.Paragraph) and numbered.match(
                "".join(_plain_inline(x) for x in block.content)):
            items: list[str] = []
            while i < len(blocks) and isinstance(blocks[i], M.Paragraph) and numbered.match(
                    "".join(_plain_inline(x) for x in blocks[i].content)):
                inlines = _strip_number(blocks[i].content)
                items.append(emitter.emit_inlines(inlines, ctx).strip())
                i += 1
            lines.append("  \\begin{achievements}")
            for item in items:
                lines.append("    \\item " + item)
            lines.append("  \\end{achievements}")
            lines.append("")
            continue
        else:
            text = emitter.emit_block(block, ctx).strip()
            if text:
                lines.append(text)
                lines.append("")
        i += 1
    lines.append("\\end{resume}")
    return "\n".join(lines) + "\n"


def _strip_number(inlines: list[M.Inline]) -> list[M.Inline]:
    out = list(inlines)
    for idx, node in enumerate(out):
        if isinstance(node, M.Text):
            new = re.sub(r"^\s*\d+[.、]\s*", "", node.text, count=1)
            if new != node.text:
                out[idx] = M.Text(text=new, line=node.line)
                break
    return out


def emit_simple_env(other: dict, key: str, env: str, emitter: LatexEmitter,
                    ctx: EmitContext) -> str | None:
    content = other.get(key)
    if not content:
        return None
    return (HEADER + f"\\begin{{{env}}}\n" +
            emitter.emit_blocks(content.blocks, ctx).rstrip() +
            f"\n\\end{{{env}}}\n")


def emit_chapter(source: str, blocks: list[M.Block], emitter: LatexEmitter,
                 ctx: EmitContext) -> str:
    header = HEADER.replace("{source}", source)
    return header + emitter.emit_blocks(blocks, ctx)


def emit_main(settings: dict, profile: Profile, chapter_outputs: list[str],
              data_dir: str, bib_target: str, diag: Diagnostics,
              available: set[str] | None = None) -> str:
    available = available or set()
    degree = {"博士": "doctor", "硕士": "master"}.get(
        value_plain(settings.get("学位层次")), profile.document.get("degree", "doctor"))
    kind = "professional" if value_plain(settings.get("学位类型")) == "专业" else "academic"
    opening = "openright" if _truthy(settings.get("右页起章"), False) else "openany"
    lines = [
        "% ============================================================",
        "% 本文件由 tools/convert.py 自动生成，请勿手工修改。",
        "% ============================================================",
        f"\\documentclass[degree={degree},degree-type={kind},{opening}]{{thuthesis}}",
        "",
        "\\input{thusetup-typst}",
        # ThuThesis 7.7.1 uses 3.4 cm on the English title page (guide §2.3.2: 3.6 cm).
        r"\makeatletter",
        r"\patchcmd{\thu@titlepage@en}{3.4cm}{3.6cm}{}{\PackageWarning{typ2thu}{Check English cover margins}}",
        r"\newcommand{\thuEditMark}[1]{\begingroup\phantomsection\edef\@currentlabel{\thechapter}\label{#1}\endgroup}",
        # The dedicated 202605 authorization sheet supersedes the full example.
        r"\patchcmd{\thu@copyright@page@graduate}{其中包括：}{其中包括但不限于：}{}{\PackageWarning{typ2thu}{Check authorization wording}}",
        r"\makeatother",
        "",
        "\\begin{document}",
        "",
        "\\maketitle",
        "",
        *([] if is_blind(settings) else [f"\\input{{{data_dir}/committee}}", "\\copyrightpage"]),
        "",
        "\\frontmatter",
        f"\\input{{{data_dir}/abstract}}",
        "\\tableofcontents",
        # Preserve the active hyperref contents handler for ThuThesis appendix lists.
        r"\makeatletter\let\ttl@contentsline\contentsline\makeatother",
    ]
    if kind == "professional" and value_plain(settings.get("学位名称")) == "工程博士":
        idx = lines.index(r"\makeatother")
        lines[idx:idx] = [
            r"\patchcmd{\thu@titlepage@info}{专业领域}{类别}{}{\PackageWarning{typ2thu}{Check engineering category}}",
            r"\patchcmd{\thu@titlepage@en@graduate@professional}{\thu@titlepage@en@degree}"
            r"{\thu@titlepage@en@degree\ifx\thu@professional@field@en\empty\else in\par"
            r"{\sffamily\bfseries\thu@professional@field@en\par}\let\thu@professional@field@en\empty\fi}"
            r"{}{\PackageWarning{typ2thu}{Check engineering field}}",
        ]
    figures = _truthy(settings.get("插图清单"), True)
    tables = _truthy(settings.get("附表清单"), True)
    if figures and tables and _truthy(settings.get("合并图表清单"), False):
        lines.append("\\listoffiguresandtables")
    else:
        if figures:
            lines.append("\\listoffigures")
        if tables:
            lines.append("\\listoftables")
    if _truthy(settings.get("公式清单"), False):
        lines.extend([r"\makeatletter", r"\thu@listof{equation}", r"\makeatother"])
    if "denotation" in available and _truthy(settings.get("符号表"), True):
        lines.append(f"\\input{{{data_dir}/denotation}}")
    lines.extend(["", "\\mainmatter"])
    for ch in chapter_outputs:
        lines.append(f"\\input{{{data_dir}/{ch}}}")
    lines.extend([
        "",
        "\\backmatter",
        "",
        f"\\bibliography{{{bib_target}}}",
        "",
        "\\appendix",
    ])
    if _truthy(settings.get("附录图表入清单"), False):
        lines.append(r"\thusetup{appendix-figure-in-lof=true}")
    if "appendix" in available:
        lines.append(f"\\input{{{data_dir}/appendix}}")
    if "acknowledgements" in available:
        lines.append(f"\\input{{{data_dir}/acknowledgements}}")
    if not is_blind(settings) and profile.latex.get("statement", True):
        lines.append("\\statement")
    for name in ("resume", "comments", "resolution", "edits"):
        if name in available:
            lines.append(f"\\input{{{data_dir}/{name}}}")
    lines.extend(["", "\\end{document}"])
    if _truthy(settings.get("代码清单"), False):
        diag.warning("thuthesis 没有代码清单环境，`代码清单` 已忽略")
    return "\n".join(lines) + "\n"


def _truthy(val: Value | None, default: bool) -> bool:
    if val is None:
        return default
    if isinstance(val, IdentVal):
        return val.name == "true"
    if isinstance(val, StringVal):
        return val.value.lower() in ("true", "yes", "1")
    return default


def is_blind(settings: dict) -> bool:
    return _truthy(settings.get("盲审版本"), False)
