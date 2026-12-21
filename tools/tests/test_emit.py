from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from typ2thu import typst_parser as tp
from typ2thu.emit_latex import EmitContext, LabelRegistry, LatexEmitter
from typ2thu.errors import Diagnostics


PROJECT = Path(__file__).resolve().parent / "fixtures" / "project"


class EmitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.diag = Diagnostics()
        text = (PROJECT / "chapters/ch1.typ").read_text(encoding="utf-8")
        cls.blocks = tp.parse_chapter(text, "chapters/ch1.typ", cls.diag)
        cls.registry = LabelRegistry(cls.diag)
        cls.registry.collect(cls.blocks, "chapters/ch1.typ")
        bib = (PROJECT / "ref.bib").read_text(encoding="utf-8")
        from typ2thu.bib import parse_bib_keys
        cls.bib_keys = parse_bib_keys(bib)
        cls.emitter = LatexEmitter(cls.registry, cls.diag, cls.bib_keys)
        cls.latex = cls.emitter.emit_blocks(
            cls.blocks, EmitContext(chapter_key="chapters/ch1.typ",
                                    bib_keys=cls.bib_keys))

    def test_headings(self):
        self.assertIn("\\chapter{绪论}", self.latex)
        self.assertIn("\\label{chap:intro}", self.latex)
        self.assertIn("\\section{方法}", self.latex)
        self.assertIn("\\label{sec:method}", self.latex)

    def test_citation_page_outside_brackets(self):
        source = "#let main = [\n见 @AF2[15-17] 以及 #inlinecite(<AF3>, supplement: [29])。\n]"
        blocks = tp.parse_chapter(source, "pages.typ", self.diag)
        tex = self.emitter.emit_blocks(blocks, EmitContext(bib_keys=self.bib_keys))
        self.assertIn(r"\cite{AF2}\textsuperscript{15-17}", tex)
        self.assertIn(r"\inlinecite{AF3}\textsuperscript{29}", tex)

    def test_biblatex_report_and_thesis(self):
        from typ2thu.bib import normalize_bib
        source = ('@report{r,title={A, year=9999},date={2025-04-01},location={北京}}\n'
                  '@thesis{t,type={mathesis},institution={清华大学}}')
        bib, _ = normalize_bib(source)
        self.assertIn("@techreport{r,", bib)
        self.assertIn("year = {2025}", bib)
        self.assertIn("address = {北京}", bib)
        self.assertIn("@mastersthesis{t,", bib)
        self.assertIn("school = {清华大学}", bib)

    def test_bare_url_before_comment_and_closing_bracket(self):
        src = ("#let main = [\n详见 https://example.org/a_b/#name。保留此句。 // 注释\n"
               "请查看 https://example.org/b]")
        blocks = tp.parse_chapter(src, "urls.typ", self.diag)
        latex = self.emitter.emit_blocks(blocks, EmitContext())
        self.assertIn(r"\url{https://example.org/a_b/\#name}。保留此句。", latex)
        self.assertIn(r"\url{https://example.org/b}", latex)
        self.assertNotIn("注释", latex)

    def test_citations(self):
        self.assertIn("\\cite{AF2}", self.latex)
        self.assertIn("\\cite{AF3}", self.latex)

    def test_refs(self):
        self.assertIn("图~\\ref{fig:sample}", self.latex)
        self.assertIn("表~\\ref{tab:sample}", self.latex)
        self.assertIn("式~\\eqref{eq:sample}", self.latex)
        self.assertIn("第~\\ref{sec:method}~节", self.latex)

    def test_floats(self):
        self.assertIn("\\begin{figure}", self.latex)
        self.assertIn("\\includegraphics[width=0.5\\linewidth]{../images/sample.png}", self.latex)
        self.assertIn("\\begin{table}", self.latex)
        self.assertIn("\\toprule", self.latex)
        self.assertIn("\\begin{equation}", self.latex)
        self.assertIn("\\label{eq:sample}", self.latex)
        self.assertIn("\\caption{原生表格}", self.latex)
        self.assertIn("\\begin{tabular}{lr}", self.latex)
        self.assertIn("\\includegraphics[width=0.4\\linewidth]{../images/sample.png}", self.latex)

    def test_table_layout(self):
        self.assertIn(r"\begin{tabularx}{\thuTableWidth}", self.latex)
        self.assertIn(r"\dimexpr 0.8\linewidth", self.latex)
        self.assertIn(r"\raggedright\arraybackslash}m{\dimexpr 3cm", self.latex)
        self.assertIn(r"\raggedleft\arraybackslash}X", self.latex)
        self.assertIn(r"\hspace{8bp}", self.latex)
        self.assertIn(r"\setlength{\tabcolsep}{4bp}", self.latex)
        self.assertIn(r"0.40000000\thuTrackWidth", self.latex)

    def test_column_layout_with_spans(self):
        source = """#let main = [
#biaoge(columns: (1fr, 1fr, 2fr), body: [
| A | B | C |
| --- | --- | --- |
| alpha | b | c |
| ^/*合并*/ | 2 | 3 |
| ^ | 4 | 5 |
| end | < | < |
])
]"""
        blocks = tp.parse_chapter(source, "spans.typ", self.diag)
        tex = self.emitter.emit_blocks(blocks, EmitContext())
        self.assertIn(r"\multirow{3}{*}{alpha}", tex)
        self.assertIn(" & 2 & 3", tex)
        self.assertIn(r"\multicolumn{3}{c}{end}", tex)

    def test_table_note(self):
        self.assertIn("\\begin{threeparttable}", self.latex)
        self.assertIn("\\begin{tablenotes}", self.latex)
        # 字典形态：默认 tablenotes 版式，每条独立成条
        self.assertIn("\\item[a] 注一说明。", self.latex)
        self.assertIn("\\item[b] 注二说明。", self.latex)
        # 内容形态：整体说明，标签顶格、注文悬挂缩进 2.5em
        self.assertIn("\\item[注：] 数据为示例数据。", self.latex)
        self.assertIn("\\renewcommand{\\TPTnoteLabel}[1]{\\textnormal{#1}\\hfil}", self.latex)
        self.assertIn("\\setlength\\leftmargin{2.5em}", self.latex)
        self.assertIn("\\textsuperscript{a}", self.latex)

    def test_algorithm(self):
        self.assertIn("\\begin{algorithm}", self.latex)
        self.assertIn("\\REQUIRE", self.latex)
        self.assertIn("\\WHILE{", self.latex)
        self.assertIn("\\RETURN", self.latex)

    def test_theorem(self):
        self.assertIn("\\begin{theorem}[示例定理]", self.latex)
        self.assertIn("\\begin{proof}", self.latex)

    def test_no_errors(self):
        errors = [d.format() for d in self.diag.errors]
        self.assertFalse(errors, errors)

    def test_cjk_label(self):
        diag = Diagnostics()
        registry = LabelRegistry(diag)
        info = registry.register("图片示例", "figure", "ch")
        self.assertIsNotNone(info)
        self.assertTrue(info.latex.startswith("figure:t"))


if __name__ == "__main__":
    unittest.main()
