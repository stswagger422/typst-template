"""Typst 受控子集解析器。

设计原则：
- 只解析论文正文实际会用到的语法，不执行 Typst 代码。
- 遇到子集外写法就记录诊断，并尽量保留可转换的部分。
- 所有偏移量都基于同一份源文本，行号可直接回溯。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .errors import Diagnostics
from .source import Source
from .model import (
    Algorithm,
    AlgorithmStep,
    Block,
    BulletList,
    Cell,
    Citation,
    ContentValue,
    Emph,
    EnumList,
    Equation, Landscape, Writing,
    SubEquations, AppendixReferences,
    Figure,
    Subfigure,
    Footnote,
    Heading,
    Inline,
    LineBreak,
    Link,
    ListItem,
    MathInline,
    NoteEntry,
    OpaqueBlock,
    OpaqueInline,
    PageBreak,
    Paragraph,
    RawBlock,
    RawInline,
    Reference,
    Strong,
    Sub,
    Super,
    Table,
    TableLayout,
    TermList,
    Text,
    Theorem,
)
from . import math_convert


# ---------------------------------------------------------------- values ----

@dataclass
class Value:
    line: int | None = None


@dataclass
class StringVal(Value):
    value: str = ""


@dataclass
class NumberVal(Value):
    value: float = 0.0
    unit: str = ""


@dataclass
class IdentVal(Value):
    name: str = ""


@dataclass
class ContentVal(Value):
    content: ContentValue = field(default_factory=ContentValue)


@dataclass
class ArrayVal(Value):
    items: list[Value] = field(default_factory=list)
    named: dict[str, Value] = field(default_factory=dict)


@dataclass
class MathVal(Value):
    math: object = None


@dataclass
class LabelVal(Value):
    name: str = ""


@dataclass
class CallVal(Value):
    name: str = ""
    args: list[Value] = field(default_factory=list)
    named: dict[str, Value] = field(default_factory=dict)
    content: ContentVal | None = None


@dataclass
class ExprResult:
    value: Value | None
    end: int


# ---------------------------------------------------------------- source ----

HEADING_RE = re.compile(r"^[ \t]*(={1,6})[ \t]+(.*)$")
LIST_RE = re.compile(r"^([ \t]*)([-+])[ \t]+(.*)$")
TERM_RE = re.compile(r"^([ \t]*)/[ \t]+(.*)$")
LABEL_TAIL_RE = re.compile(r"\s*<([^<>]+)>\s*$")
BLOCK_MATH_RE = re.compile(r"^[ \t]*\$[ \t]")

# Read bare links before looking for // comments. Leave sentence punctuation
# and closing markup delimiters for the surrounding Typst parser.
BARE_URL = re.compile(r"https?://[^\s<>\"\\\x60\[\]{}，。；：、！？（）“”‘’《》]+", re.I)


def bare_url(text: str, pos: int, end: int) -> str:
    match = BARE_URL.match(text, pos, end)
    if not match:
        return ""
    url = match.group().rstrip(".,;:!?")
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1]
    return url


BLOCK_FUNCS = {
    "equation", "landscape", "datatable", "subequations", "apprefs", "figure", "tupian", "biaoge", "three_line_table",
    "algorithm", "theorem", "lemma", "definition", "proof", "corollary",
    "remark", "proposition", "assumption", "example", "exercise", "problem",
    "conjecture", "axiom", "pagebreak", "bibliography", "heading",
    "let", "set", "show", "import", "include",
}

INLINE_FUNCS = {
    "refs", "abbr", "symbol", "qty", "todo", "added", "deleted", "replaced",
    "footnote", "link", "super", "sub", "strong", "emph", "raw", "text",
    "cite", "inlinecite", "supercite", "h", "v", "linebreak", "sym", "lorem", "emoji",
}

THEOREM_KINDS = {"theorem", "lemma", "definition", "proof", "corollary",
                 "remark", "proposition", "assumption", "example", "exercise",
                 "problem", "conjecture", "axiom"}


class TypstParser:
    def __init__(self, src: Source, start: int = 0, end: int | None = None):
        self.src = src
        self.text = src.text
        self.pos = start
        self.end = len(self.text) if end is None else end
        self.diag = src.diagnostics
        self.filename = src.filename

    # ---------------------------------------------------------- helpers ----
    def line(self, pos: int | None = None) -> int:
        return self.src.line_of(self.pos if pos is None else pos)

    def error(self, message: str, pos: int | None = None) -> None:
        self.diag.error(message, self.filename, self.line(pos))

    def warning(self, message: str, pos: int | None = None) -> None:
        self.diag.warning(message, self.filename, self.line(pos))

    def at_line_start(self, pos: int | None = None) -> bool:
        p = self.pos if pos is None else pos
        ls = self.src.line_start(p)
        return self.text[ls:p].strip() == ""

    def skip_line(self) -> None:
        e = self.src.line_end(self.pos)
        self.pos = min(e + 1, self.end)

    def skip_ws_comments(self) -> None:
        while self.pos < self.end:
            ch = self.text[self.pos]
            if ch in " \t\r\n":
                self.pos += 1
            elif ch == "/" and self.pos + 1 < self.end and self.text[self.pos + 1] == "/":
                self.skip_line()
            elif ch == "/" and self.pos + 1 < self.end and self.text[self.pos + 1] == "*":
                self.skip_block_comment()
            else:
                break

    def skip_block_comment(self) -> None:
        depth = 0
        while self.pos < self.end:
            if self.text.startswith("/*", self.pos):
                depth += 1
                self.pos += 2
            elif self.text.startswith("*/", self.pos):
                depth -= 1
                self.pos += 2
                if depth <= 0:
                    return
            else:
                self.pos += 1

    def skip_blank_lines_and_comments(self) -> None:
        """跳过空行与整行注释，但保留行首缩进（列表嵌套依赖缩进）。"""
        while self.pos < self.end:
            if self.at_line_start():
                line_end = self.src.line_end(self.pos)
                line = self.text[self.pos:line_end]
                if line.strip() == "":
                    self.pos = min(line_end + 1, self.end)
                    continue
                if line.lstrip().startswith("//"):
                    self.pos = min(line_end + 1, self.end)
                    continue
                if line.lstrip().startswith("/*"):
                    self.skip_block_comment()
                    continue
                break
            if self.text[self.pos] in " \t\r\n":
                self.pos += 1
                continue
            break

    # ------------------------------------------------------ block parser ----
    def parse_blocks(self) -> list[Block]:
        blocks: list[Block] = []
        while True:
            self.skip_blank_lines_and_comments()
            if self.pos >= self.end:
                break
            if not self.at_line_start():
                # 从行中间开始（例如代码块之后），先收集到行尾
                blocks.append(self.parse_paragraph())
                continue

            line_end = self.src.line_end(self.pos)
            line = self.text[self.pos:line_end]

            m = HEADING_RE.match(line)
            if m:
                blocks.append(self.parse_heading(m))
                continue

            m = TERM_RE.match(line)
            if m:
                blocks.append(self.parse_term_list(m.group(1)))
                continue

            m = LIST_RE.match(line)
            if m:
                blocks.append(self.parse_list(m.group(1), m.group(2)))
                continue

            stripped = line.lstrip()
            if stripped.startswith("```"):
                blocks.append(self.parse_raw_block(stripped))
                continue

            if BLOCK_MATH_RE.match(line):
                blocks.append(self.parse_block_math())
                continue

            if stripped.startswith("#"):
                name = self.peek_func_name(self.pos + len(line) - len(stripped))
                if name in BLOCK_FUNCS:
                    blk = self.parse_block_func(name)
                    if isinstance(blk, _BlockGroup):
                        blocks.extend(blk.blocks)
                    elif blk is not None:
                        blocks.append(blk)
                    continue

            blocks.append(self.parse_paragraph())
        return blocks

    def parse_heading(self, m: re.Match) -> Heading:
        level = len(m.group(1))
        raw = m.group(2)
        body_pos = self.pos + m.start(2)
        body_text = raw
        label = None
        lm = LABEL_TAIL_RE.search(body_text)
        if lm:
            label = lm.group(1).strip()
            body_text = body_text[:lm.start()].rstrip()
        line_no = self.line()
        content = self.parse_inlines_range(body_pos, body_pos + len(body_text)) if body_text else []
        self.pos = self.src.line_end(self.pos) + 1
        return Heading(level=level, content=content, label=label, numbered=True,
                       line=line_no)

    def parse_term_list(self, indent: str) -> TermList:
        items: list[tuple[list[Inline], list[Inline]]] = []
        base_indent = len(indent)
        line_no = self.line()
        while self.pos < self.end:
            line_end = self.src.line_end(self.pos)
            line = self.text[self.pos:line_end]
            m = TERM_RE.match(line)
            if not m or len(m.group(1)) != base_indent:
                break
            rest = m.group(2)
            colon = self.find_term_colon(rest)
            if colon < 0:
                term_text, desc_text = rest.strip(), ""
            else:
                term_text, desc_text = rest[:colon].strip(), rest[colon + 1:].strip()
            term_start = self.text.find(term_text, self.pos) if term_text else self.pos
            term = self.parse_inlines_range(term_start, term_start + len(term_text)) if term_text else []
            desc_pos = self.text.find(desc_text, term_start + len(term_text)) if desc_text else term_start
            desc = self.parse_inlines_range(desc_pos, desc_pos + len(desc_text)) if desc_text else []
            items.append((term, desc))
            self.pos = line_end + 1
            # 跳过空行与注释
            while self.pos < self.end:
                save = self.pos
                self.skip_ws_comments()
                if self.pos >= self.end:
                    break
                if self.at_line_start():
                    nxt_end = self.src.line_end(self.pos)
                    nxt = self.text[self.pos:nxt_end]
                    m2 = TERM_RE.match(nxt)
                    if m2 and len(m2.group(1)) == base_indent:
                        break
                self.pos = save
                break
        return TermList(items=items, line=line_no)

    @staticmethod
    def find_term_colon(text: str) -> int:
        depth = 0
        for i, ch in enumerate(text):
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
            elif ch == ":" and depth == 0:
                return i
        return -1

    def parse_list(self, indent: str, marker: str) -> Block:
        base = len(indent)
        items: list[ListItem] = []
        line_no = self.line()
        while self.pos < self.end:
            line_end = self.src.line_end(self.pos)
            line = self.text[self.pos:line_end]
            m = LIST_RE.match(line)
            if not m or len(m.group(1)) != base or m.group(2) != marker:
                break
            item_line = self.pos
            item_parts: list[str] = [m.group(3)]
            self.pos = line_end + 1
            pending_blanks: list[str] = []
            while self.pos < self.end:
                nxt_end = self.src.line_end(self.pos)
                nxt = self.text[self.pos:nxt_end]
                if nxt.strip() == "":
                    pending_blanks.append("")
                    self.pos = nxt_end + 1
                    continue
                nxt_indent = len(nxt) - len(nxt.lstrip())
                nm = LIST_RE.match(nxt)
                if nm and nxt_indent == base:
                    break
                if nxt_indent <= base and not nxt.lstrip().startswith("```"):
                    break
                item_parts.extend(pending_blanks)
                pending_blanks = []
                item_parts.append(nxt)
                self.pos = nxt_end + 1
            nonempty = [ln for ln in item_parts if ln.strip()]
            common = min((len(ln) - len(ln.lstrip()) for ln in nonempty), default=0)
            item_text = "\n".join(ln[common:] if ln.strip() else "" for ln in item_parts).strip("\n")
            item_src = Source(item_text, self.filename, self.diag, root=self.src.root,
                              line_offset=self.src.line_of(item_line) - 1)
            item_blocks = TypstParser(item_src).parse_blocks()
            items.append(ListItem(blocks=item_blocks, line=self.src.line_of(item_line)))
        cls = BulletList if marker == "-" else EnumList
        return cls(items=items, line=line_no)

    def parse_raw_block(self, stripped: str) -> RawBlock:
        line_no = self.line()
        ticks = len(stripped) - len(stripped.lstrip("`"))
        lang = stripped[ticks:].strip()
        # 移动到下一行
        self.pos = self.src.line_end(self.pos) + 1
        content_lines: list[str] = []
        while self.pos < self.end:
            line_end = self.src.line_end(self.pos)
            line = self.text[self.pos:line_end]
            if line.strip().startswith("`" * ticks):
                self.pos = line_end + 1
                break
            content_lines.append(line)
            self.pos = line_end + 1
        else:
            self.error("代码块没有闭合", line_no)
        return RawBlock(text="\n".join(content_lines), lang=lang, line=line_no)

    def parse_block_math(self) -> Equation:
        line_no = self.line()
        start = self.pos
        open_pos = self.text.find("$", start)
        close = self.find_math_end(open_pos + 1)
        if close < 0:
            self.error("行间公式没有闭合的 $", line_no)
            self.skip_line()
            return Equation(math=None, line=line_no)
        raw = self.text[open_pos + 1:close]
        math = math_convert.parse_math(raw, self.src, open_pos + 1, self.diag)
        self.pos = close + 1
        # 跳过行内空白，找 label
        p = self.pos
        while p < self.end and self.text[p] in " \t\r\n":
            p += 1
        label = None
        if p < self.end and self.text[p] == "<":
            gt = self.text.find(">", p)
            if gt > 0 and self.text.find("\n", p, gt) < 0:
                label = self.text[p + 1:gt].strip()
                self.pos = gt + 1
        # 移到行尾
        self.pos = self.src.line_end(self.pos) + 1
        return Equation(math=math, label=label, line=line_no)

    def find_math_end(self, start: int) -> int:
        p = start
        while p < self.end:
            ch = self.text[p]
            if ch == "\\" and p + 1 < self.end:
                p += 2
                continue
            if ch == "$":
                return p
            p += 1
        return -1

    def peek_func_name(self, pos: int) -> str | None:
        if pos >= self.end or self.text[pos] != "#":
            return None
        name, _ = read_ident(self.text, pos + 1, self.end)
        return name or None

    def parse_block_func(self, name: str) -> Block | None:
        line_no = self.line()
        while self.pos < self.end and self.text[self.pos] in " \t":
            self.pos += 1
        before = self.pos
        result = self.parse_code_expr()
        if result.value is None:
            # parse_code_expr 对 #set/#show 等已经跳到下一行；避免重复跳行
            if self.pos == before:
                self.skip_line()
            return None
        val = result.value
        label = None
        # figure 等函数的 label 可能在参数里，也可能尾随 <...>
        p = self.pos
        while p < self.end and self.text[p] in " \t\r\n":
            p += 1
        if p < self.end and self.text[p] == "<":
            gt = self.text.find(">", p)
            if gt > 0 and "\n" not in self.text[p:gt]:
                label = self.text[p + 1:gt].strip()
                self.pos = gt + 1

        block = self.value_to_block(name, val, label, line_no)
        # 同一行剩余的文本作为段落
        line_end = self.src.line_end(self.pos)
        if self.pos < line_end and self.text[self.pos:line_end].strip():
            rest = self.text[self.pos:line_end].strip()
            pos = self.text.find(rest, self.pos)
            inlines = self.parse_inlines_range(pos, pos + len(rest))
            self.pos = line_end + 1
            # 用一个容器块把图/表与尾随文字分开
            from .model import OpaqueBlock as _O
            return _BlockGroup(blocks=[block, Paragraph(content=inlines, line=line_no)], line=line_no)
        self.pos = self.src.line_end(self.pos) + 1
        return block

    def value_to_block(self, name: str, val: Value, label: str | None,
                       line_no: int) -> Block | None:
        if isinstance(val, CallVal):
            if name == "landscape":
                return Landscape(blocks=val.content.content.blocks if val.content else [], line=line_no)
            if name == "equation":
                math = val.named.get("body")
                if not isinstance(math, MathVal):
                    self.diag.error("equation 需要 body: $...$", self.filename, line_no)
                    return None
                return Equation(math=math.math, label=label or label_value(val.named.get("label")),
                                tag=string_value(val.named.get("tag")),
                                numbered=string_value(val.named.get("numbered")) != "false", line=line_no)
            if name in ("subequations", "apprefs"):
                items = array_items(val.args[0]) if val.args else []
                if not items or (name == "subequations" and len(items) > 26):
                    self.error(f"{name} 需要非空条目数组，子公式最多 26 行", line_no)
                rows, entries = [], []
                for item in items:
                    fields = item.named if isinstance(item, ArrayVal) else {}
                    body = fields.get("body")
                    target = label_value(fields.get("label"))
                    if name == "subequations" and isinstance(body, MathVal):
                        rows.append(Equation(math=body.math, label=target, line=line_no))
                    elif name == "apprefs" and target and isinstance(body, ContentVal):
                        entries.append((target, content_inlines(body)))
                    else:
                        self.error(f"请检查 {name} 的 body 和 label", line_no)
                if name == "subequations":
                    return SubEquations(rows=rows, line=line_no)
                return AppendixReferences(entries=entries, line=line_no)
            if name in ("figure",):
                return self.call_to_figure(val, label, line_no)
            if name in ("tupian",):
                return self.call_to_tupian(val, label, line_no)
            if name in ("biaoge", "three_line_table", "datatable"):
                return self.call_to_biaoge(val, label, line_no)
            if name == "algorithm":
                return self.call_to_algorithm(val, label, line_no)
            if name in THEOREM_KINDS:
                return self.call_to_theorem(name, val, label, line_no)
            if name == "heading":
                level = int(number_value(val.named.get("level"), 1))
                numbering = val.named.get("numbering")
                numbered = not (isinstance(numbering, IdentVal) and numbering.name == "none")
                return Heading(level=level, content=content_inlines_from_call(val),
                               label=label or label_value(val.named.get("label")),
                               numbered=numbered, line=line_no)
            if name == "pagebreak":
                return PageBreak(line=line_no)
            if name == "bibliography":
                return None
        if isinstance(val, IdentVal):
            if val.name == "pagebreak":
                return PageBreak(line=line_no)
        self.error(f"不支持的块级表达式 `#{name}`", line_no)
        return OpaqueBlock(text=self.text[self.pos:max(self.pos, self.src.line_end(self.pos))],
                           reason=f"unsupported block function {name}", line=line_no)

    # ------------------------------------------------------- block funcs ----
    def call_to_figure(self, call: CallVal, label: str | None, line_no: int) -> Block:
        body = call.args[0] if call.args else call.named.get("body")
        caption = content_inlines(call.named.get("caption"))
        caption_label = label
        if isinstance(body, CallVal) and body.name == "image":
            path = string_value(body.args[0]) if body.args else ""
            width = dimension_value(body.named.get("width"))
            fig_label = caption_label or call_label(call)
            return Figure(image=path, width=width, caption=caption, label=fig_label,
                          line=line_no)
        if isinstance(body, CallVal) and body.name == "table":
            return self.call_to_table(body, caption, caption_label or call_label(call), line_no)
        if isinstance(body, ContentVal) and body.content.raw.strip().startswith("```"):
            self.warning("figure 中的代码块按普通代码块处理", line_no)
            return RawBlock(text=body.content.raw.strip().strip("`"), line=line_no)
        self.error("figure 的主体只支持 image(...) 或 table(...)", line_no)
        return OpaqueBlock(text=call.name, reason="unsupported figure body", line=line_no)

    def call_to_tupian(self, call: CallVal, label: str | None, line_no: int) -> Block:
        body = call.named.get("body") or (call.args[0] if call.args else None)
        if isinstance(body, ArrayVal):
            panels = []
            if not 1 <= len(body.items) <= 26:
                self.error("每组需要 1 至 26 幅子图", line_no)
            for item in body.items:
                fields = item.named if isinstance(item, ArrayVal) else {}
                path = string_value(fields.get("image"))
                if not path or "caption" not in fields:
                    self.error("子图需要 image 路径和 caption 分图题", line_no)
                    continue
                panels.append(Subfigure(path, content_inlines(fields["caption"]),
                                        label_value(fields.get("label")), dimension_value(fields.get("width")),
                                        int(number_value(fields.get("colspan"), 1)),
                                        int(number_value(fields.get("rowspan"), 1)),
                                        dimension_value(fields.get("height")),
                                        string_value(fields.get("fit")) or "contain",
                                        string_value(fields.get("align")) or "center"))
            cols = call.named.get("columns", NumberVal(value=2))
            tracks = []
            if isinstance(cols, ArrayVal) and cols.items and all(isinstance(x, NumberVal) and x.unit in ("fr","%","cm","mm","pt","em","in") for x in cols.items):
                tracks = [(x.value, x.unit) for x in cols.items]
                cols = NumberVal(value=len(tracks))
            if not isinstance(cols, NumberVal) or cols.unit or cols.value < 1 or int(cols.value) != cols.value:
                self.error("columns 必须为正整数", line_no)
                cols = NumberVal(value=2)
            return Figure(
                panels=panels, tracks=tracks, columns=int(cols.value),
                width=dimension_value(call.named.get("width")),
                column_gap=dimension_value(call.named.get("column-gutter")) or "12pt",
                row_gap=dimension_value(call.named.get("row-gutter")) or "10pt",
                caption=content_inlines(call.named.get("caption")),
                legend=content_inlines(call.named.get("legend")),
                label=label or label_value(call.named.get("label")), line=line_no)
        if isinstance(body, StringVal):
            path = body.value
        elif isinstance(body, CallVal) and body.name == "image":
            path = string_value(body.args[0]) if body.args else ""
        else:
            self.error("tupian 的 body 需要是图片路径字符串", line_no)
            path = ""
        width = dimension_value(call.named.get("width"))
        caption = content_inlines(call.named.get("caption"))
        legend = content_inlines(call.named.get("legend"))
        fig_label = label or label_value(call.named.get("label"))
        return Figure(image=path, width=width, caption=caption, legend=legend,
                      label=fig_label, line=line_no)

    def table_layout(self, call: CallVal, table: Table, line_no: int) -> None:
        opts = call.named
        count = len(table.rows[0]) if table.rows else 0

        def invalid(message):
            self.diag.error(message, self.filename, line_no)

        if "align" in opts:
            value = opts["align"]
            aligns = value.items if isinstance(value, ArrayVal) else [value] * count
            if len(aligns) != count or any(
                not isinstance(a, IdentVal) or a.name not in ("left", "center", "right")
                for a in aligns
            ):
                invalid("align 请填写 left、center、right 或与列数一致的对齐数组")
            else:
                table.aligns = [align_char(a) for a in aligns]

        if not count or not opts.keys() & {"width", "columns", "column-gutter", "inset"}:
            return
        units = {"cm", "mm", "pt", "in", "em"}

        def length(value, key, default):
            if value is None:
                return default
            if isinstance(value, NumberVal) and value.unit in units and value.value >= 0:
                return f"{value.value:g}" + ("bp" if value.unit == "pt" else value.unit)
            invalid(f"{key} 需要非负长度，如 6pt")
            return default

        width = opts.get("width", IdentVal(name="auto"))
        natural = isinstance(width, IdentVal) and width.name == "auto"
        target = r"\linewidth"
        if isinstance(width, NumberVal) and width.unit == "%" and 0 < width.value <= 100:
            target = dimension_value(width)
        elif isinstance(width, NumberVal) and width.value <= 0:
            invalid("width 必须大于零")
        elif not natural:
            target = length(width, "width", target)
        cols = opts.get("columns", IdentVal(name="auto"))
        if isinstance(cols, IdentVal) and cols.name == "auto":
            tracks = [(0, "auto") if natural else (1, "fr")] * count
        elif isinstance(cols, ArrayVal) and len(cols.items) == count:
            tracks = []
            for col in cols.items:
                if isinstance(col, IdentVal) and col.name == "auto":
                    tracks.append((0, "auto"))
                elif isinstance(col, NumberVal) and col.unit in units | {"fr", "%"} and col.value > 0:
                    tracks.append((col.value, col.unit))
                else:
                    invalid("columns 只支持 auto、正长度、百分比和 fr 字面量")
                    return
        else:
            invalid(f"columns 应为包含 {count} 个列宽的数组")
            return
        if sum(n for n, u in tracks if u == "%") > 100 + 1e-8:
            invalid("columns 百分比合计超过 100%")
        padding = opts.get("inset")
        if isinstance(padding, ArrayVal):
            if padding.items or padding.named.keys() - {"x", "y"}:
                invalid("转换器仅支持 inset: (x: 长度, y: 长度)")
            x, y = padding.named.get("x"), padding.named.get("y")
            pad_x, pad_y = length(x, "inset.x", "0pt"), length(y, "inset.y", "0pt")
        else:
            pad_x = length(padding, "inset", "1em")
            pad_y = length(padding, "inset", "3bp")
        gap_value = opts.get("column-gutter")
        if isinstance(gap_value, IdentVal) and gap_value.name == "auto":
            gap_value = None
        default_gap = "1.5em" if natural and isinstance(cols, IdentVal) else "0pt"
        gap = length(gap_value, "column-gutter", default_gap)
        table.layout = TableLayout(tracks, target, gap, pad_x, pad_y)

    def call_to_biaoge(self, call: CallVal, label: str | None, line_no: int) -> Block:
        caption = content_inlines(call.named.get("caption"))
        body = call.named.get("body")
        if body is None and len(call.args) >= 2:
            caption = content_inlines(call.args[0])
            body = call.args[1]
        if call.name == "datatable":
            from .data import load_table
            sheet = call.named.get("sheet", NumberVal(value=0))
            try:
                table = load_table(self.src.root, string_value(call.named.get("file")),
                                   int(sheet.value) if isinstance(sheet, NumberVal) else string_value(sheet),
                                   int(number_value(call.named.get("precision"), -1)),
                                   int(number_value(call.named.get("header-rows"), 1)), line_no)
            except (OSError, ValueError, IndexError, KeyError, ImportError) as exc:
                self.diag.error(f"数据表读取失败：{exc}", self.filename, line_no)
                return OpaqueBlock(text="datatable", reason=str(exc), line=line_no)
        elif isinstance(body, ContentVal):
            table = parse_markdown_table(body, self, line_no)
        else:
            self.error("biaoge 需要 body: [Markdown 表格]", line_no)
            return OpaqueBlock(text="biaoge", reason="missing body", line=line_no)
        table.long = string_value(call.named.get("long")) == "true"
        table.header_rows = int(number_value(call.named.get("header-rows"), table.header_rows))
        if not 0 <= table.header_rows <= len(table.rows):
            self.diag.error("表头行数不合法", self.filename, line_no)
        for rule in array_items(call.named.get("header-lines")):
            nums = [int(number_value(v, 0)) for v in array_items(rule)]
            if len(nums) == 3 and 1 <= nums[0] < table.header_rows and 1 <= nums[1] <= nums[2] <= len(table.rows[0]):
                table.rules.append(tuple(nums))
            else:
                self.diag.error("局部横线需要 (表头行, 起列, 末列)", self.filename, line_no)
        self.table_layout(call, table, line_no)
        table.caption = caption
        table.label = label or label_value(call.named.get("label"))
        note_val = call.named.get("note")
        if isinstance(note_val, ContentVal):
            # 内容形态：整体说明，自动加“注：”前缀
            text = content_inlines(note_val)
            if text:
                table.note = [NoteEntry(marker=None, text=text)]
        elif isinstance(note_val, ArrayVal) and note_val.named:
            # 字典形态 (a: [..], b: [..])：每条独立成条，上标标签
            entries = [NoteEntry(marker=k, text=content_inlines(v))
                       for k, v in note_val.named.items()]
            if any(e.text for e in entries):
                table.note = entries
        return table

    def call_to_table(self, call: CallVal, caption: list[Inline], label: str | None,
                      line_no: int) -> Table:
        columns = call.named.get("columns")
        ncols = 0
        if isinstance(columns, NumberVal):
            ncols = int(columns.value)
        elif isinstance(columns, ArrayVal):
            ncols = len(columns.items)
        aligns = None
        al = call.named.get("align")
        if isinstance(al, ArrayVal):
            aligns = [align_char(v) for v in al.items]
        elif isinstance(al, IdentVal):
            aligns = [align_char(al)] * max(ncols, 1)
        cells: list[Cell] = []
        header_cells: list[Cell] = []
        header_rows = 0

        def add_cell(v: Value, target: list[Cell]) -> None:
            if isinstance(v, ContentVal):
                target.append(Cell(content=content_inlines(v)))
            elif isinstance(v, CallVal) and v.name == "table.cell":
                colspan = int(number_value(v.named.get("colspan"), 1))
                rowspan = int(number_value(v.named.get("rowspan"), 1))
                body = v.args[0] if v.args else v.named.get("body")
                target.append(Cell(content=content_inlines(body), colspan=colspan,
                                   rowspan=rowspan))
            elif isinstance(v, CallVal) and v.name == "table.header":
                nonlocal header_rows
                header_rows = max(header_rows, 1)
                for a in v.args:
                    add_cell(a, header_cells)
            elif isinstance(v, CallVal) and v.name in ("table.hline", "table.vline"):
                return
            else:
                self.warning("table 中忽略了非单元格参数", line_no)

        for a in call.args:
            add_cell(a, cells)
        if not ncols:
            ncols = max(1, len(cells) or len(header_cells))
        rows: list[list[Cell]] = []
        if header_cells:
            rows.extend(chunk(header_cells, ncols))
        rows.extend(chunk(cells, ncols))
        return Table(rows=rows, header_rows=header_rows or (1 if header_cells else 0),
                     caption=caption, label=label, aligns=aligns, line=line_no)

    def call_to_algorithm(self, call: CallVal, label: str | None, line_no: int) -> Block:
        caption = content_inlines(call.named.get("caption"))
        steps_val = call.named.get("steps")
        steps: list[AlgorithmStep] = []
        if isinstance(steps_val, ArrayVal):
            steps = [self.step_from_value(v) for v in steps_val.items]
        return Algorithm(caption=caption,
                         label=label or label_value(call.named.get("label")),
                         input=content_inlines(call.named.get("input")),
                         output=content_inlines(call.named.get("output")),
                         steps=steps, line=line_no)

    def step_from_value(self, v: Value) -> AlgorithmStep:
        if isinstance(v, ContentVal):
            return AlgorithmStep(kind="state", content=content_inlines(v))
        if isinstance(v, ArrayVal):
            d = v.named
            if "while" in d:
                return AlgorithmStep(kind="while", content=content_inlines(d["while"]),
                                     then=[self.step_from_value(x) for x in array_items(d.get("do"))])
            if "if" in d:
                return AlgorithmStep(kind="if", content=content_inlines(d["if"]),
                                     then=[self.step_from_value(x) for x in array_items(d.get("then"))],
                                     otherwise=[self.step_from_value(x) for x in array_items(d.get("else"))])
            if "for" in d:
                return AlgorithmStep(kind="for", content=content_inlines(d["for"]),
                                     then=[self.step_from_value(x) for x in array_items(d.get("do"))])
            if "return" in d:
                return AlgorithmStep(kind="return", content=content_inlines(d["return"]))
            if "comment" in d:
                return AlgorithmStep(kind="comment", content=content_inlines(d["comment"]))
        self.warning("无法识别的算法步骤，已忽略", None)
        return AlgorithmStep(kind="state", content=[])

    def call_to_theorem(self, name: str, call: CallVal, label: str | None,
                        line_no: int) -> Block:
        title = content_inlines(call.named.get("title"))
        body = call.content.content.blocks if call.content else []
        if not body and call.args:
            body = [Paragraph(content=content_inlines(call.args[0]), line=line_no)]
        return Theorem(kind=name, title=title, content=body,
                       label=label or label_value(call.named.get("label")), line=line_no)

    # ------------------------------------------------------- paragraphs ----
    def parse_paragraph(self) -> Paragraph:
        line_no = self.line()
        start = self.pos
        end = start
        first = True
        while self.pos < self.end:
            line_end = self.src.line_end(self.pos)
            line = self.text[self.pos:line_end]
            if not first:
                if line.strip() == "":
                    if self.group_depth(start, self.pos) > 0:
                        end = line_end
                        self.pos = line_end + 1
                        continue
                    break
                if self.is_block_starter(self.pos, start):
                    break
            end = line_end
            self.pos = line_end + 1
            first = False
        content = self.parse_inlines_range(start, end)
        return Paragraph(content=content, line=line_no)

    def is_block_starter(self, pos: int, para_start: int | None = None) -> bool:
        if not self.at_line_start(pos):
            return False
        if para_start is not None and self.group_depth(para_start, pos) > 0:
            return False
        line_end = self.src.line_end(pos)
        line = self.text[pos:line_end]
        if HEADING_RE.match(line) or LIST_RE.match(line) or TERM_RE.match(line):
            return True
        if line.lstrip().startswith("```"):
            return True
        if BLOCK_MATH_RE.match(line):
            return True
        stripped = line.lstrip()
        if stripped.startswith("#"):
            name = self.peek_func_name(pos + len(line) - len(stripped))
            if name in BLOCK_FUNCS:
                return True
        return False

    def group_depth(self, start: int, pos: int) -> int:
        depth = 0
        i = start
        while i < pos:
            ch = self.text[i]
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                i = skip_string(self.text, i, pos)
                continue
            if ch in "hH" and (url := bare_url(self.text, i, pos)):
                i += len(url)
                continue
            if self.text.startswith("//", i):
                nl = self.text.find("\n", i, pos)
                i = pos if nl < 0 else nl + 1
                continue
            if self.text.startswith("/*", i):
                d = 1
                i += 2
                while i < pos and d:
                    if self.text.startswith("/*", i):
                        d += 1
                        i += 2
                    elif self.text.startswith("*/", i):
                        d -= 1
                        i += 2
                    else:
                        i += 1
                continue
            if ch == "`":
                ticks = 1
                while i + ticks < pos and self.text[i + ticks] == "`":
                    ticks += 1
                close = self.text.find("`" * ticks, i + ticks, pos)
                i = pos if close < 0 else close + ticks
                continue
            if ch == "$":
                close = self.find_math_end(i + 1)
                i = pos if close < 0 or close >= pos else close + 1
                continue
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
            i += 1
        return depth

    # ---------------------------------------------------------- inlines ----
    def parse_inlines_range(self, start: int, end: int) -> list[Inline]:
        out: list[Inline] = []
        i = start
        buf: list[str] = []

        def flush() -> None:
            if buf:
                text = "".join(buf)
                if text:
                    out.append(Text(text=text, line=self.src.line_of(start)))
                buf.clear()

        while i < end:
            ch = self.text[i]
            if ch == "\\":
                nxt = self.text[i + 1] if i + 1 < end else ""
                if nxt == "\n":
                    flush()
                    out.append(LineBreak(line=self.src.line_of(i)))
                    i += 2
                    continue
                if nxt in "#*_$<>@\\`[]{}":
                    buf.append(nxt)
                    i += 2
                    continue
                if nxt == " ":
                    buf.append(" ")
                    i += 2
                    continue
                buf.append("\\")
                i += 1
                continue
            if ch == "\n":
                buf.append(" ")
                i += 1
                continue
            if ch in "hH" and (url := bare_url(self.text, i, end)):
                flush()
                out.append(Link(url=url, line=self.src.line_of(i)))
                i += len(url)
                continue
            if ch == "/" and i + 1 < end:
                if self.text[i + 1] == "/":
                    while i < end and self.text[i] != "\n":
                        i += 1
                    continue
                if self.text[i + 1] == "*":
                    depth = 0
                    while i < end:
                        if self.text.startswith("/*", i):
                            depth += 1
                            i += 2
                        elif self.text.startswith("*/", i):
                            depth -= 1
                            i += 2
                            if depth <= 0:
                                break
                        else:
                            i += 1
                    continue
            if ch == "*":
                close = self.find_inline_close(i + 1, end, "*")
                if close > i:
                    flush()
                    out.append(Strong(children=self.parse_inlines_range(i + 1, close),
                                      line=self.src.line_of(i)))
                    i = close + 1
                    continue
            if ch == "_":
                close = self.find_inline_close(i + 1, end, "_")
                if close > i:
                    flush()
                    out.append(Emph(children=self.parse_inlines_range(i + 1, close),
                                    line=self.src.line_of(i)))
                    i = close + 1
                    continue
            if ch == "`":
                close = self.text.find("`", i + 1, end)
                if close > i:
                    flush()
                    out.append(RawInline(text=self.text[i + 1:close],
                                         line=self.src.line_of(i)))
                    i = close + 1
                    continue
            if ch == "$":
                close = self.find_math_end(i + 1)
                if close > i and close < end:
                    flush()
                    math = math_convert.parse_math(self.text[i + 1:close], self.src,
                                                   i + 1, self.diag)
                    out.append(MathInline(math=math, line=self.src.line_of(i)))
                    i = close + 1
                    continue
            if ch == "@":
                name, j = self.read_label_name(i + 1, end)
                if name:
                    flush()
                    supplement = None
                    if j < end and self.text[j] == "[":
                        close = self.find_matching(j, end, "[", "]")
                        if close > j:
                            supplement = self.parse_inlines_range(j + 1, close)
                            j = close + 1
                    out.append(Reference(name=name, supplement=supplement, line=self.src.line_of(i)))
                    i = j
                    continue
            if ch == "#":
                saved_pos, saved_end = self.pos, self.end
                self.pos, self.end = i, end
                expr = self.parse_code_expr()
                self.pos, self.end = saved_pos, saved_end
                if expr.value is not None and expr.end > i:
                    flush()
                    out.extend(self.value_to_inlines(expr.value, self.src.line_of(i)))
                    i = expr.end
                    continue
                buf.append(ch)
                i += 1
                continue
            if ch == "<":
                # 行内 label：本子集只支持标题/图表/公式上的 label
                gt = self.text.find(">", i + 1, end)
                if gt > i:
                    self.warning("行内 label 已忽略", self.src.line_of(i))
                    i = gt + 1
                    continue
            buf.append(ch)
            i += 1
        flush()
        return out

    def find_inline_close(self, start: int, end: int, char: str) -> int:
        i = start
        while i < end:
            if self.text[i] == "\\":
                i += 2
                continue
            if self.text[i] == "\n" and i + 1 < end and self.text[i + 1] == "\n":
                return -1
            if self.text[i] == char:
                return i
            i += 1
        return -1

    def read_label_name(self, start: int, end: int) -> tuple[str, int]:
        i = start
        while i < end:
            ch = self.text[i]
            if ch.isalnum() or ch in "_-:.":
                i += 1
            else:
                break
        return self.text[start:i], i

    def find_matching(self, start: int, end: int, open_ch: str, close_ch: str) -> int:
        depth = 0
        i = start
        while i < end:
            ch = self.text[i]
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                i = skip_string(self.text, i, end)
                continue
            if ch in "hH" and (url := bare_url(self.text, i, end)):
                i += len(url)
                continue
            if self.text.startswith("//", i):
                nl = self.text.find("\n", i)
                i = end if nl < 0 else nl + 1
                continue
            if self.text.startswith("/*", i):
                depth_c = 1
                i += 2
                while i < end and depth_c:
                    if self.text.startswith("/*", i):
                        depth_c += 1
                        i += 2
                    elif self.text.startswith("*/", i):
                        depth_c -= 1
                        i += 2
                    else:
                        i += 1
                continue
            if ch == "`":
                ticks = 1
                while i + ticks < end and self.text[i + ticks] == "`":
                    ticks += 1
                close = self.text.find("`" * ticks, i + ticks, end)
                i = end if close < 0 else close + ticks
                continue
            if ch == "$":
                close = self.find_math_end(i + 1)
                i = end if close < 0 else close + 1
                continue
            if ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    return i
            elif ch in "([{":
                pair = {"(": ")", "[": "]", "{": "}"}[ch]
                close = self.find_matching(i, end, ch, pair)
                i = end if close < 0 else close + 1
                continue
            i += 1
        return -1

    # ------------------------------------------------------ expressions ----
    def parse_code_expr(self) -> ExprResult:
        if self.pos >= self.end or self.text[self.pos] != "#":
            return ExprResult(None, self.pos)
        start = self.pos
        self.pos += 1
        if self.pos < self.end and self.text[self.pos] == "[":
            open_pos = self.pos
            close = self.find_matching(open_pos, self.end, "[", "]")
            if close > open_pos:
                inner = self.text[open_pos + 1:close]
                sub_src = Source(inner, self.filename, self.diag, root=self.src.root,
                                 line_offset=self.src.line_of(open_pos) - 1)
                sub = TypstParser(sub_src)
                content = ContentVal(
                    content=ContentValue(blocks=sub.parse_blocks(), raw=inner),
                    line=self.src.line_of(open_pos))
                self.pos = close + 1
                return ExprResult(content, self.pos)
            self.error("内容块没有闭合", open_pos)
            return ExprResult(None, open_pos + 1)
        name, j = read_ident(self.text, self.pos, self.end)
        if not name:
            self.error("无法解析 # 表达式", start)
            return ExprResult(None, start + 1)
        self.pos = j
        if name in ("set", "show"):
            if name == "set":
                self.warning("已忽略 Typst 排版设置 #set（版式由 thuthesis 控制）", start)
            else:
                self.warning(
                    "已忽略 Typst 样式/替换规则 #show（版式由 thuthesis 控制；"
                    "如需替换后的文本，请直接写出）", start)
            self.skip_line()
            return ExprResult(None, self.pos)
        if name in ("let", "import", "include"):
            self.error(f"不支持的 Typst 语句 #{name}", start)
            self.skip_line()
            return ExprResult(None, self.pos)
        call = CallVal(name=name, line=self.src.line_of(start))
        # 参数
        save = self.pos
        while self.pos < self.end and self.text[self.pos] in " \t":
            self.pos += 1
        if self.pos < self.end and self.text[self.pos] == "(":
            args, named, end = self.parse_arg_list(self.pos, self.end)
            call.args, call.named = args, named
            self.pos = end
        # 内容块
        save2 = self.pos
        while self.pos < self.end and self.text[self.pos] in " \t":
            self.pos += 1
        if self.pos < self.end and self.text[self.pos] == "[":
            close = self.find_matching(self.pos, self.end, "[", "]")
            if close > self.pos:
                inner_start = self.pos + 1
                inner = self.text[inner_start:close]
                sub_src = Source(inner, self.filename, self.diag, root=self.src.root,
                                 line_offset=self.src.line_of(self.pos) - 1)
                sub = TypstParser(sub_src)
                blocks = sub.parse_blocks()
                call.content = ContentVal(content=ContentValue(blocks=blocks, raw=inner),
                                          line=self.src.line_of(self.pos))
                self.pos = close + 1
            else:
                self.error("内容块没有闭合", self.pos)
                self.pos = save2
        else:
            self.pos = save2
        if name == "replaced" and self.text.startswith("[", self.pos):
            call.named["replacement"], self.pos = self.parse_value(self.pos, self.end)
        return ExprResult(call, self.pos)

    def parse_arg_list(self, open_pos: int, end: int) -> tuple[list[Value], dict[str, Value], int]:
        args: list[Value] = []
        named: dict[str, Value] = {}
        i = open_pos + 1
        while i < end:
            i = skip_ws(self.text, i, end)
            if i >= end:
                break
            if self.text[i] == ")":
                return args, named, i + 1
            if self.text[i] == ",":
                i += 1
                continue
            # named?
            if self.text[i] == '"':
                j = skip_string(self.text, i, end)
                key = self.text[i+1:j-1]
            else:
                key, j = read_ident(self.text, i, end)
            if key:
                j2 = skip_ws(self.text, j, end)
                if j2 < end and self.text[j2] == ":":
                    i = j2 + 1
                    val, i = self.parse_value(i, end)
                    named[key] = val
                else:
                    val, i = self.parse_value(i, end)
                    args.append(val)
            else:
                val, i = self.parse_value(i, end)
                args.append(val)
            i = skip_ws(self.text, i, end)
        self.error("参数列表没有闭合的 )", open_pos)
        return args, named, end

    def parse_value(self, i: int, end: int) -> tuple[Value, int]:
        i = skip_ws(self.text, i, end)
        if i >= end:
            return IdentVal(name="none"), end
        line_no = self.src.line_of(i)
        ch = self.text[i]
        if ch == '"':
            j = skip_string(self.text, i, end)
            raw = self.text[i:j]
            return StringVal(value=unescape_string(raw), line=line_no), j
        if ch == "[":
            close = self.find_matching(i, end, "[", "]")
            if close < 0:
                self.error("内容块没有闭合", i)
                return IdentVal(name="none", line=line_no), end
            inner = self.text[i + 1:close]
            sub_src = Source(inner, self.filename, self.diag, root=self.src.root,
                             line_offset=self.src.line_of(i) - 1)
            sub = TypstParser(sub_src)
            blocks = sub.parse_blocks()
            return ContentVal(content=ContentValue(blocks=blocks, raw=inner),
                              line=line_no), close + 1
        if ch == "(":
            close = self.find_matching(i, end, "(", ")")
            if close < 0:
                self.error("括号没有闭合", i)
                return IdentVal(name="none", line=line_no), end
            items, named, _ = self.parse_arg_list(i, close + 1)
            return ArrayVal(items=items, named=named, line=line_no), close + 1
        if ch == "<":
            gt = self.text.find(">", i + 1, end)
            if gt > i:
                return LabelVal(name=self.text[i + 1:gt].strip(), line=line_no), gt + 1
        if ch == "$":
            close = self.find_math_end(i + 1)
            if 0 < close < end:
                math = math_convert.parse_math(self.text[i + 1:close], self.src, i + 1,
                                               self.diag)
                return MathVal(math=math, line=line_no), close + 1
        m = re.match(r"(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*(%|[a-zA-Z]+)?", self.text[i:end])
        if m:
            unit = m.group(2) or ""
            return NumberVal(value=float(m.group(1)), unit=unit, line=line_no), i + m.end()
        name, j = read_ident(self.text, i, end)
        if name:
            save = j
            j2 = skip_ws(self.text, j, end)
            if j2 < end and self.text[j2] == "(":
                args, named, after = self.parse_arg_list(j2, end)
                call = CallVal(name=name, args=args, named=named, line=line_no)
                # 内容块
                k = skip_ws(self.text, after, end)
                if k < end and self.text[k] == "[":
                    close = self.find_matching(k, end, "[", "]")
                    if close > k:
                        inner = self.text[k + 1:close]
                        sub_src = Source(inner, self.filename, self.diag, root=self.src.root,
                                         line_offset=self.src.line_of(k) - 1)
                        sub = TypstParser(sub_src)
                        call.content = ContentVal(
                            content=ContentValue(blocks=sub.parse_blocks(), raw=inner),
                            line=self.src.line_of(k))
                        return call, close + 1
                return call, after
            return IdentVal(name=name, line=line_no), j
        self.warning(f"无法识别的参数值 `{self.text[i:i + 20]}`", i)
        return IdentVal(name="none", line=line_no), i + 1

    # ------------------------------------------------- inline conversion ----
    def value_to_inlines(self, val: Value, line_no: int) -> list[Inline]:
        if isinstance(val, CallVal):
            n = val.name
            if n in ("refs", "symbol", "abbr", "qty", "todo", "added", "deleted", "replaced"):
                args = [a.name if isinstance(a, LabelVal) else str(a.value) if isinstance(a, NumberVal)
                        else string_value(a) for a in val.args]
                if (n in ("symbol", "abbr") and len(args) != 1) or (n == "qty" and len(args) != 2):
                    self.diag.error(f"#{n} 的参数数量错误", self.filename, line_no)
                    return []
                if n == "qty":
                    args += [str(int(number_value(val.named.get(key), -1))) for key in ("precision", "sig")]
                old = content_inlines(val.content)
                new = content_inlines(val.named.get("replacement"))
                if n == "added":
                    old, new = [], old
                return [Writing(kind=n, args=args, old=old, new=new, line=line_no)]
            if n == "footnote":
                content = val.content.content.blocks if val.content else []
                if not content and val.args:
                    content = [Paragraph(content=content_inlines(val.args[0]), line=line_no)]
                return [Footnote(content=content, line=line_no)]
            if n == "link":
                url = string_value(val.args[0]) if val.args else ""
                children = content_inlines(val.content.content.blocks[0].content
                                           if val.content and val.content.content.blocks and
                                           isinstance(val.content.content.blocks[0], Paragraph)
                                           else ContentVal(content=ContentValue(blocks=[])))
                if not children and len(val.args) > 1:
                    children = content_inlines(val.args[1])
                return [Link(url=url, children=children, line=line_no)]
            if n in ("strong", "emph", "super", "sub"):
                children = content_inlines_from_call(val)
                cls = {"strong": Strong, "emph": Emph, "super": Super, "sub": Sub}[n]
                return [cls(children=children, line=line_no)]
            if n == "raw":
                text = string_value(val.args[0]) if val.args and isinstance(val.args[0], StringVal) else ""
                if val.content:
                    text = val.content.content.raw
                return [RawInline(text=text, line=line_no)]
            if n == "text":
                children = content_inlines_from_call(val)
                if val.named:
                    self.warning("text(...) 的字体/字号参数已忽略，排版交给 LaTeX 模板", line_no)
                return children
            if n in ("cite", "inlinecite", "supercite"):
                key = ""
                if val.args:
                    a = val.args[0]
                    if isinstance(a, LabelVal):
                        key = a.name
                    elif isinstance(a, StringVal):
                        key = a.value
                suffix = val.named.get("supplement") or (val.args[1] if len(val.args) > 1 else None)
                return [Citation(key=key, style=n, supplement=content_inlines(suffix), line=line_no)]
            if n == "h":
                return [Text(text=" ", line=line_no)]
            if n == "v":
                self.warning("行内 v(...) 已忽略，版式交给 LaTeX 模板", line_no)
                return []
            if n == "linebreak":
                return [LineBreak(line=line_no)]
            if n == "sym":
                return []
            if n == "lorem":
                self.warning("#lorem 仅用于示例，已忽略", line_no)
                return []
            if n.startswith("sym."):
                sym = SYMBOLS.get(n[4:], "")
                if sym:
                    return [Text(text=sym, line=line_no)]
                self.warning(f"未映射的符号 #{n}", line_no)
                return [OpaqueInline(text=n, reason="symbol", line=line_no)]
            self.warning(f"忽略不支持的函数 #{n}", line_no)
            return [OpaqueInline(text=n, reason="unsupported function", line=line_no)]
        if isinstance(val, IdentVal):
            if val.name.startswith("sym."):
                sym = SYMBOLS.get(val.name[4:], "")
                if sym:
                    return [Text(text=sym, line=line_no)]
                self.warning(f"未映射的符号 #{val.name}", line_no)
                return []
            if val.name in ("none", "auto", "true", "false"):
                return []
            self.warning(f"忽略裸标识符 #{val.name}", line_no)
            return []
        if isinstance(val, ContentVal):
            return content_inlines(val)
        if isinstance(val, StringVal):
            return [Text(text=val.value, line=line_no)]
        self.warning("无法转换的行内表达式", line_no)
        return []


class _BlockGroup(Block):
    """内部容器：把块级调用与同一行尾随文字放在一起。"""

    def __init__(self, blocks: list[Block] | None = None, line: int | None = None):
        super().__init__(line=line)
        self.blocks = blocks or []


# ------------------------------------------------------------- utilities ----

def skip_ws(text: str, i: int, end: int) -> int:
    """跳过空白与 Typst 注释（表达式解析中使用）。"""
    while i < end:
        ch = text[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if text.startswith("//", i):
            nl = text.find("\n", i, end)
            i = end if nl < 0 else nl + 1
            continue
        if text.startswith("/*", i):
            depth = 1
            i += 2
            while i < end and depth:
                if text.startswith("/*", i):
                    depth += 1
                    i += 2
                elif text.startswith("*/", i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            continue
        break
    return i


def read_ident(text: str, i: int, end: int) -> tuple[str, int]:
    """读取 Typst 标识符（支持中文、连字符、点号、下划线）。"""
    if i >= end:
        return "", i
    ch = text[i]
    if not (ch.isalpha() or ch == "_"):
        return "", i
    j = i + 1
    while j < end:
        c = text[j]
        if c.isalnum() or c in "_.-":
            j += 1
        else:
            break
    return text[i:j], j


def skip_string(text: str, i: int, end: int) -> int:
    assert text[i] == '"'
    i += 1
    while i < end:
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == '"':
            return i + 1
        i += 1
    return end


def unescape_string(raw: str) -> str:
    body = raw[1:-1] if raw.startswith('"') and raw.endswith('"') else raw
    out = []
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            nxt = body[i + 1]
            mapping = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
            out.append(mapping.get(nxt, nxt))
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def content_inlines(val) -> list[Inline]:
    if isinstance(val, ContentVal):
        return content_inlines(val.content.blocks)
    if isinstance(val, ContentValue):
        return content_inlines(val.blocks)
    if isinstance(val, list):
        out: list[Inline] = []
        for b in val:
            if isinstance(b, Paragraph):
                if out:
                    out.append(Text(text="\n"))
                out.extend(b.content)
            elif isinstance(b, BulletList):
                for item in b.items:
                    for ib in item.blocks:
                        if isinstance(ib, Paragraph):
                            out.extend(ib.content)
            elif isinstance(b, (RawBlock,)):
                out.append(Text(text=b.text))
            elif isinstance(b, Inline):
                out.append(b)
        return out
    if isinstance(val, Inline):
        return [val]
    return []


def content_inlines_from_call(call: CallVal) -> list[Inline]:
    if call.content:
        return content_inlines(call.content)
    if call.args:
        return content_inlines(call.args[0])
    return []


def string_value(val) -> str:
    if isinstance(val, StringVal):
        return val.value
    if isinstance(val, IdentVal):
        return val.name
    return ""


def number_value(val, default: float) -> float:
    if isinstance(val, NumberVal):
        return val.value
    return default


def dimension_value(val) -> str | None:
    if isinstance(val, NumberVal):
        if val.unit == "%":
            return f"{val.value / 100:g}\\linewidth"
        if val.unit in ("pt", "em", "cm", "mm", "in"):
            return f"{val.value:g}{val.unit}"
        return f"{val.value:g}pt"
    if isinstance(val, StringVal):
        return val.value
    return None


def label_value(val) -> str | None:
    if isinstance(val, LabelVal):
        return val.name
    if isinstance(val, StringVal):
        return val.value
    return None


def call_label(call: CallVal) -> str | None:
    return label_value(call.named.get("label"))


def align_char(val) -> str:
    name = val.name if isinstance(val, IdentVal) else ""
    return {"left": "l", "center": "c", "right": "r"}.get(name, "c")


def array_items(val) -> list[Value]:
    if isinstance(val, ArrayVal):
        return val.items
    if val is None:
        return []
    return [val]


def chunk(items: list, n: int) -> list[list]:
    return [items[i:i + n] for i in range(0, len(items), n)]


def parse_markdown_table(content: ContentVal, parser: TypstParser, line_no: int) -> Table:
    """解析 tablem 使用的 Markdown 风格表格。"""
    text = content.content.raw
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    rows_text: list[str] = []
    aligns: list[str] = []
    for ln in lines:
        if re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?", ln):
            cells = split_md_row(ln)
            aligns = []
            for c in cells:
                c = c.strip()
                if c.startswith(":") and c.endswith(":"):
                    aligns.append("c")
                elif c.endswith(":"):
                    aligns.append("r")
                elif c.startswith(":"):
                    aligns.append("l")
                else:
                    aligns.append("c")
            continue
        rows_text.append(ln)
    rows: list[list[Cell]] = []
    ncols = len(aligns) if aligns else 0
    for ln in rows_text:
        cells = split_md_row(ln)
        if not ncols:
            ncols = len(cells)
        row: list[Cell] = []
        for c in cells:
            c = c.strip()
            # A comment after a merge marker is invisible to tablem.
            merge = re.fullmatch(r"([\^<])(?:\s*/\*.*?\*/)*", c)
            if merge:
                c = merge.group(1)
            if c == "^":
                row.append(Cell(content=[], rowspan=0))  # 0 表示延续上一行
            elif c == "<":
                row.append(Cell(content=[], colspan=0))  # 0 表示延续左侧
            else:
                inlines = parser.parse_inlines_range(0, 0) if not c else parse_fragment_inlines(parser, c)
                row.append(Cell(content=inlines))
        rows.append(row)
    return Table(rows=rows, header_rows=1 if aligns else 0, caption=[], label=None,
                 aligns=aligns or ["c"] * ncols, line=line_no)


def split_md_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    cells: list[str] = []
    buf: list[str] = []
    esc = False
    for ch in s:
        if esc:
            buf.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
            buf.append(ch)
        elif ch == "|":
            cells.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    cells.append("".join(buf))
    return cells


def parse_fragment_inlines(parser: TypstParser, fragment: str) -> list[Inline]:
    sub_src = Source(fragment, parser.filename, parser.diag)
    sub = TypstParser(sub_src)
    return sub.parse_inlines_range(0, len(fragment))


# ------------------------------------------------------- file utilities ----

def extract_main_content(text: str, filename: str, diag: Diagnostics, root=None) -> tuple[Source, int, int] | None:
    """提取章节文件里 `#let main = [ ... ]` 的内容范围。"""
    m = re.search(r"#let\s+main\s*=\s*\[", text)
    if not m:
        return None
    open_pos = m.end() - 1
    src = Source(text, filename, diag, root=root)
    p = TypstParser(src)
    close = p.find_matching(open_pos, len(text), "[", "]")
    if close < 0:
        diag.error("章节文件的 main 内容块没有闭合", filename, src.line_of(open_pos))
        return None
    return src, open_pos + 1, close


def parse_chapter(text: str, filename: str, diag: Diagnostics, root=None) -> list[Block]:
    extracted = extract_main_content(text, filename, diag, root)
    if extracted is None:
        # 直接把文件当正文，跳过模板包装语句
        src = Source(text, filename, diag, root=root)
        lines = text.splitlines()
        keep: list[str] = []
        in_block = False
        for ln in lines:
            s = ln.strip()
            if s.startswith("#import") or s.startswith("#show:") \
                    or s.startswith("#bibliography") or s == "#main":
                keep.append("")
                continue
            if s.startswith("#let ") and not s.startswith("#let main"):
                in_block = True
                keep.append("")
                continue
            if in_block:
                if s.endswith("]") or s == "]":
                    in_block = False
                keep.append("")
                continue
            keep.append(ln)
        src2 = Source("\n".join(keep), filename, diag, root=root)
        return TypstParser(src2).parse_blocks()
    src, start, end = extracted
    return TypstParser(src, start, end).parse_blocks()


def parse_let_file(text: str, filename: str, diag: Diagnostics, root=None) -> dict[str, Value]:
    """解析 metadata.typ 顶层的 #let 定义。"""
    src = Source(text, filename, diag, root=root)
    parser = TypstParser(src)
    values: dict[str, Value] = {}
    pos = 0
    while pos < len(text):
        m = re.search(r"#let\s+([^\s=]+)\s*=", text[pos:])
        if not m:
            break
        name = m.group(1)
        eq_end = pos + m.end()
        parser.pos = eq_end
        val, end = parser.parse_value(eq_end, len(text))
        values[name] = val
        pos = max(end, eq_end)
    return values


def parse_metadata(text: str, filename: str, diag: Diagnostics, root=None) -> tuple[dict, dict[str, ContentValue]]:
    values = parse_let_file(text, filename, diag, root)
    settings: dict = {}
    sv = values.get("settings")
    if isinstance(sv, ArrayVal):
        for k, v in sv.named.items():
            settings[k] = v
    other: dict[str, ContentValue] = {}
    oc = values.get("other_contents")
    if isinstance(oc, ArrayVal):
        for k, v in oc.named.items():
            if isinstance(v, IdentVal) and v.name in values:
                v = values[v.name]
            if isinstance(v, ContentVal):
                other[k] = v.content
    # 兼容直接使用 other_contents 的键
    for k, v in values.items():
        if isinstance(v, ContentVal) and k not in ("settings", "other_contents"):
            other.setdefault(k, v.content)
    return settings, other


def chapter_imports(main_text: str) -> list[str]:
    """从 main.typ 提取章节文件的调用顺序。"""
    imports: dict[str, str] = {}
    for m in re.finditer(r'#import\s+"([^"]+\.typ)"\s*:\s*([^\n]+)', main_text):
        path = m.group(1)
        for item in re.split(r",", m.group(2)):
            item = item.strip()
            am = re.match(r"(\w+)\s+as\s+(\w+)", item)
            if am:
                imports[am.group(2)] = path
    order: list[str] = []
    for m in re.finditer(r"(?m)^\s*#([A-Za-z_]\w*)\s*$", main_text):
        alias = m.group(1)
        if alias in imports and imports[alias] not in order:
            order.append(imports[alias])
    if not order:
        # 退化：按 import 出现顺序
        for path in imports.values():
            if path not in order:
                order.append(path)
    return order


SYMBOLS = {
    "Delta": "Δ", "delta": "δ", "alpha": "α", "beta": "β", "gamma": "γ",
    "epsilon": "ε", "theta": "θ", "lambda": "λ", "mu": "μ", "pi": "π",
    "sigma": "σ", "tau": "τ", "phi": "φ", "omega": "ω", "Omega": "Ω",
    "Phi": "Φ", "Psi": "Ψ", "kappa": "κ", "eta": "η", "rho": "ρ",
    "to": "→", "arrow.r": "→", "arrow.l": "←", "infinity": "∞", "oo": "∞",
    "times": "×", "dot": "·", "plus.minus": "±", "less.eq": "≤",
    "greater.eq": "≥", "not.eq": "≠", "approx": "≈", "in": "∈",
    "subset": "⊂", "union": "∪", "sect": "∩", "partial": "∂", "nabla": "∇",
}
