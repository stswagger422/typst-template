"""转换器内部 AST。

只建模受控子集，不试图复刻 Typst 的完整内容树。
所有节点都带 line（1-based，便于报告）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------- inline ----

@dataclass
class Inline:
    line: int | None = None


@dataclass
class Writing(Inline):
    kind: str = ""
    args: list[str] = field(default_factory=list)
    old: list[Inline] = field(default_factory=list)
    new: list[Inline] = field(default_factory=list)


@dataclass
class Text(Inline):
    text: str = ""


@dataclass
class Strong(Inline):
    children: list["Inline"] = field(default_factory=list)


@dataclass
class Emph(Inline):
    children: list["Inline"] = field(default_factory=list)


@dataclass
class RawInline(Inline):
    text: str = ""


@dataclass
class MathInline(Inline):
    math: "MathNode | None" = None


@dataclass
class Reference(Inline):
    """Typst `@label`（非文献引用）。"""
    name: str = ""
    supplement: list[Inline] | None = None


@dataclass
class Citation(Inline):
    style: str = "cite"
    """Typst `@key`（文献引用），可带 supplement。"""
    key: str = ""
    supplement: list["Inline"] | None = None


@dataclass
class Footnote(Inline):
    content: list["Block"] = field(default_factory=list)


@dataclass
class Link(Inline):
    url: str = ""
    children: list["Inline"] = field(default_factory=list)


@dataclass
class Super(Inline):
    children: list["Inline"] = field(default_factory=list)


@dataclass
class Sub(Inline):
    children: list["Inline"] = field(default_factory=list)


@dataclass
class LineBreak(Inline):
    pass


@dataclass
class OpaqueInline(Inline):
    """无法转换但需要保留位置信息的行内片段。"""
    text: str = ""
    reason: str = ""


# ----------------------------------------------------------------- block ----

@dataclass
class Block:
    line: int | None = None


@dataclass
class Heading(Block):
    level: int = 1
    content: list[Inline] = field(default_factory=list)
    label: str | None = None
    numbered: bool = True


@dataclass
class Paragraph(Block):
    content: list[Inline] = field(default_factory=list)


@dataclass
class ListItem:
    blocks: list[Block] = field(default_factory=list)
    line: int | None = None


@dataclass
class BulletList(Block):
    items: list[ListItem] = field(default_factory=list)


@dataclass
class EnumList(Block):
    items: list[ListItem] = field(default_factory=list)


@dataclass
class TermList(Block):
    items: list[tuple[list[Inline], list[Inline]]] = field(default_factory=list)


@dataclass
class Landscape(Block):
    blocks: list[Block] = field(default_factory=list)


@dataclass
class Equation(Block):
    numbered: bool = True
    tag: str = ""
    math: "MathNode | None" = None
    label: str | None = None


@dataclass
class SubEquations(Block):
    rows: list[Equation] = field(default_factory=list)


@dataclass
class AppendixReferences(Block):
    entries: list[tuple[str, list[Inline]]] = field(default_factory=list)


@dataclass
class RawBlock(Block):
    text: str = ""
    lang: str = ""


@dataclass
class Subfigure:
    image: str
    caption: list[Inline]
    label: str | None = None
    width: str | None = None
    colspan: int = 1
    rowspan: int = 1
    height: str | None = None
    fit: str = "contain"
    align: str = "center"


@dataclass
class Figure(Block):
    image: str = ""
    width: str | None = None
    caption: list[Inline] = field(default_factory=list)
    legend: list[Inline] | None = None
    label: str | None = None
    tracks: list[tuple[float, str]] = field(default_factory=list)
    panels: list[Subfigure] = field(default_factory=list)
    columns: int = 2
    column_gap: str = "12pt"
    row_gap: str = "10pt"


@dataclass
class Cell:
    content: list[Inline] = field(default_factory=list)
    colspan: int = 1
    rowspan: int = 1


@dataclass
class NoteEntry:
    """一条表注。marker 为 None 表示整体说明（Typst 侧渲染为“注：…”前缀），
    否则是字典形态的上标标签条目，对应 tablenotes 的 \\item[marker]。"""

    marker: str | None = None
    text: list[Inline] = field(default_factory=list)


@dataclass
class TableLayout:
    # Each pair is a Typst track value and its unit (auto, fr, %, cm, ...).
    tracks: list[tuple[float, str]]
    width: str = r"\linewidth"
    gap: str = "1.5em"
    pad_x: str = "1em"
    pad_y: str = "3bp"


@dataclass
class Table(Block):
    long: bool = False
    rules: list[tuple[int, int, int]] = field(default_factory=list)
    rows: list[list[Cell]] = field(default_factory=list)
    header_rows: int = 1
    caption: list[Inline] = field(default_factory=list)
    label: str | None = None
    aligns: list[str] | None = None
    layout: TableLayout | None = None
    note: list[NoteEntry] | None = None  # biaoge/three_line_table 的 note 参数（表注）


@dataclass
class AlgorithmStep:
    kind: str = "state"          # state | while | if | for | return | comment
    content: list[Inline] = field(default_factory=list)
    then: list["AlgorithmStep"] = field(default_factory=list)
    otherwise: list["AlgorithmStep"] = field(default_factory=list)
    line: int | None = None


@dataclass
class Algorithm(Block):
    caption: list[Inline] = field(default_factory=list)
    label: str | None = None
    input: list[Inline] | None = None
    output: list[Inline] | None = None
    steps: list[AlgorithmStep] = field(default_factory=list)


@dataclass
class Theorem(Block):
    kind: str = "theorem"        # theorem | lemma | definition | proof ...
    title: list[Inline] | None = None
    content: list[Block] = field(default_factory=list)
    label: str | None = None


@dataclass
class PageBreak(Block):
    pass


@dataclass
class OpaqueBlock(Block):
    text: str = ""
    reason: str = ""


# ------------------------------------------------------------------ math ----

@dataclass
class MathNode:
    line: int | None = None


@dataclass
class MathText(MathNode):
    text: str = ""


@dataclass
class MathSequence(MathNode):
    items: list[MathNode] = field(default_factory=list)


@dataclass
class MathAttach(MathNode):
    base: MathNode | None = None
    sub: MathNode | None = None
    sup: MathNode | None = None


@dataclass
class MathFrac(MathNode):
    numerator: MathNode | None = None
    denominator: MathNode | None = None


@dataclass
class MathSqrt(MathNode):
    index: MathNode | None = None
    body: MathNode | None = None


@dataclass
class MathCall(MathNode):
    name: str = ""
    args: list[MathNode] = field(default_factory=list)
    named: dict[str, MathNode] = field(default_factory=dict)


@dataclass
class MathMatrix(MathNode):
    rows: list[list[MathNode]] = field(default_factory=list)
    delim: str = "("


@dataclass
class MathCases(MathNode):
    rows: list[list[MathNode]] = field(default_factory=list)


@dataclass
class MathDelimited(MathNode):
    open: str = "("
    close: str = ")"
    body: MathNode | None = None


@dataclass
class MathRows(MathNode):
    """顶层带 & / \\ 的多行公式。"""
    rows: list[list[MathNode]] = field(default_factory=list)


@dataclass
class MathTextNode(MathNode):
    """公式里的字符串 / \\text{}。"""
    text: str = ""


@dataclass
class MathUnknown(MathNode):
    text: str = ""
    reason: str = ""


# --------------------------------------------------------------- content ----

@dataclass
class ContentValue:
    """Typst 内容块 [ ... ] 的解析结果。"""
    blocks: list[Block] = field(default_factory=list)
    raw: str = ""


@dataclass
class Settings:
    """从 metadata.typ 提取出的论文配置。"""
    values: dict[str, Any] = field(default_factory=dict)
    other: dict[str, ContentValue] = field(default_factory=dict)
