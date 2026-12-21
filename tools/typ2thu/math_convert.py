"""Typst 数学公式 → LaTeX 数学。

只覆盖论文常用的数学子集；未识别的函数/符号会产生诊断，并尽量输出可编译的占位形式。
"""

from __future__ import annotations

from dataclasses import dataclass

from . import model as M
from .errors import Diagnostics
from .source import Source


# ------------------------------------------------------------------ tokens ---

@dataclass
class Tok:
    kind: str
    text: str
    pos: int


MULTI_OPS = ["<=>", "->>", "<<-", "|->", "<=", ">=", "!=", "=>", "->", "<-",
             ":=", "...", "..", "~~", "==="]


def tokenize(raw: str, base: int, src: Source, diag: Diagnostics) -> list[Tok]:
    toks: list[Tok] = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if raw.startswith("//", i):
            nl = raw.find("\n", i)
            i = n if nl < 0 else nl + 1
            continue
        if ch == '"':
            j = i + 1
            buf = []
            while j < n:
                if raw[j] == "\\" and j + 1 < n:
                    buf.append(raw[j:j + 2])
                    j += 2
                    continue
                if raw[j] == '"':
                    break
                buf.append(raw[j])
                j += 1
            toks.append(Tok("str", unescape("".join(buf)), i))
            i = min(j + 1, n)
            continue
        if ch.isdigit():
            j = i
            while j < n and (raw[j].isdigit() or raw[j] == "."):
                j += 1
            toks.append(Tok("num", raw[i:j], i))
            i = j
            continue
        if ch.isalpha():
            j = i
            while j < n and raw[j].isalnum():
                j += 1
            # 允许 integral.cont 这类带点的符号名
            if j < n and raw[j] == ".":
                k = j + 1
                while k < n and raw[k].isalnum():
                    k += 1
                if raw[i:k] in SYMBOLS:
                    j = k
            toks.append(Tok("ident", raw[i:j], i))
            i = j
            continue
        matched = None
        for op in MULTI_OPS:
            if raw.startswith(op, i):
                matched = op
                break
        if matched:
            toks.append(Tok("op", matched, i))
            i += len(matched)
            continue
        single = {
            "(": "lparen", ")": "rparen", "[": "lbracket", "]": "rbracket",
            "{": "lbrace", "}": "rbrace", ",": "comma", ";": "semi",
            "&": "amp", "\\": "break",
        }
        if ch in single:
            toks.append(Tok(single[ch], ch, i))
        elif ch == "#":
            diag.error("公式中的 # 嵌入表达式暂不支持", src.filename,
                       src.line_of(base + i))
            toks.append(Tok("op", "?", i))
        else:
            toks.append(Tok("op", ch, i))
        i += 1
    toks.append(Tok("end", "", n))
    return toks


def unescape(s: str) -> str:
    return s.replace('\\"', '"').replace("\\\\", "\\")


# ------------------------------------------------------------------ parser ---

GREEK = {
    "alpha": "\\alpha", "beta": "\\beta", "gamma": "\\gamma", "delta": "\\delta",
    "epsilon": "\\epsilon", "varepsilon": "\\varepsilon", "zeta": "\\zeta",
    "eta": "\\eta", "theta": "\\theta", "vartheta": "\\vartheta",
    "iota": "\\iota", "kappa": "\\kappa", "lambda": "\\lambda", "mu": "\\mu",
    "nu": "\\nu", "xi": "\\xi", "pi": "\\pi", "varpi": "\\varpi",
    "rho": "\\rho", "varrho": "\\varrho", "sigma": "\\sigma",
    "varsigma": "\\varsigma", "tau": "\\tau", "upsilon": "\\upsilon",
    "phi": "\\phi", "varphi": "\\varphi", "chi": "\\chi", "psi": "\\psi",
    "omega": "\\omega",
    "Gamma": "\\Gamma", "Delta": "\\Delta", "Theta": "\\Theta",
    "Lambda": "\\Lambda", "Xi": "\\Xi", "Pi": "\\Pi", "Sigma": "\\Sigma",
    "Upsilon": "\\Upsilon", "Phi": "\\Phi", "Psi": "\\Psi", "Omega": "\\Omega",
}

SYMBOLS = {
    "times": "\\times", "dot": "\\cdot", "dot.op": "\\cdot",
    "plus.minus": "\\pm", "minus.plus": "\\mp",
    "less.eq": "\\leq", "greater.eq": "\\geq", "not.eq": "\\neq",
    "approx": "\\approx", "equiv": "\\equiv", "sim": "\\sim",
    "propto": "\\propto", "in": "\\in", "in.not": "\\notin",
    "subset": "\\subset", "subset.eq": "\\subseteq", "union": "\\cup",
    "sect": "\\cap", "oo": "\\infty", "infinity": "\\infty",
    "partial": "\\partial", "nabla": "\\nabla",
    "arrow.r": "\\to", "arrow.l": "\\leftarrow", "arrow.r.long": "\\longrightarrow",
    "arrow.t": "\\uparrow", "arrow.b": "\\downarrow",
    "arrow.l.r": "\\leftrightarrow", "arrow.t.b": "\\updownarrow",
    "arrow.double.r": "\\Rightarrow", "arrow.double.l": "\\Leftarrow",
    "arrow.l.r.double": "\\Leftrightarrow",
    "dots": "\\ldots", "dots.h": "\\ldots", "dots.v": "\\vdots",
    "dots.c": "\\cdots", "dots.down": "\\ddots", "comma": ",",
    "colon": ":", "semicolon": ";",
    "div": "\\div", "degree": "^\\circ", "angle": "\\angle",
    "triangle": "\\triangle", "square": "\\square",
    "parallel": "\\parallel", "perp": "\\perp", "uparrow": "\\uparrow",
    "downarrow": "\\downarrow",
    "sum": "\\sum", "product": "\\prod", "integral": "\\int",
    "integral.double": "\\iint", "integral.triple": "\\iiint",
    "integral.cont": "\\oint", "lim": "\\lim",
    "min": "\\min", "max": "\\max", "sin": "\\sin", "cos": "\\cos",
    "tan": "\\tan", "cot": "\\cot", "sec": "\\sec", "csc": "\\csc",
    "log": "\\log", "ln": "\\ln", "exp": "\\exp", "det": "\\det",
    "dim": "\\dim", "deg": "\\deg", "gcd": "\\gcd", "inf": "\\inf",
    "sup": "\\sup", "arg": "\\arg", "Pr": "\\Pr",
    "lt": "<", "gt": ">", "eq": "=", "plus": "+", "minus": "-",
    "slash": "/", "ast": "*", "star": "\\star", "circle": "\\circ",
    "compose": "\\circ", "xor": "\\oplus", "tensor": "\\otimes",
    "dif": "\\dif", "differential": "\\dif",
    "lt.eq": "\\leq", "gt.eq": "\\geq",
    "forall": "\\forall", "exists": "\\exists", "not": "\\neg",
    "and": "\\land", "or": "\\lor", "therefore": "\\therefore",
    "because": "\\because",
}

OP_TOKENS = {
    "<=": "\\leq", ">=": "\\geq", "!=": "\\neq", "->": "\\to",
    "<-": "\\leftarrow", "=>": "\\Rightarrow", "<=>": "\\Leftrightarrow",
    ":=": "\\mathrel{:=}", "...": "\\ldots", "->>": "\\twoheadrightarrow",
    "<<-": "\\hookleftarrow", "|->": "\\mapsto",
}

# 需要直立的函数名（避免被当成斜体变量）
UPRIGHT = {
    "sin", "cos", "tan", "cot", "sec", "csc", "log", "ln", "exp", "det",
    "dim", "deg", "gcd", "inf", "sup", "arg", "Pr", "lim", "min", "max",
    "tr", "rank", "diag", "sgn", "Re", "Im",
}

ACCENTS = {
    "hat": "\\hat", "tilde": "\\tilde", "dot": "\\dot", "ddot": "\\ddot",
    "bar": "\\bar", "overline": "\\overline", "underline": "\\underline",
    "overbrace": "\\overbrace", "underbrace": "\\underbrace",
    "arrow": "\\vec", "acute": "\\acute", "grave": "\\grave",
    "breve": "\\breve", "caron": "\\check", "macron": "\\bar",
}

FUNCS = {
    "symbol", "matbold", "vecbold", "diff", "deriv", "pderiv", "trans", "inv", "diag", "real", "imag",
    "frac", "sqrt", "root", "binom", "cases", "mat", "vec", "lr",
    "abs", "norm", "floor", "ceil", "round", "attach", "script",
    *ACCENTS.keys(), "bold", "italic", "upright", "op", "text",
    "accent", "limits", "display", "inline", "cal", "bb", "frak",
    "sans", "mono", "bm",
}

DELIM_MAP = {
    "(": "(", ")": ")", "[": "[", "]": "]", "|": "|", ".": ".",
    "{": "\\{", "}": "\\}", "||": "\\|", "langle": "\\langle",
    "rangle": "\\rangle", "floor": "\\lfloor", "ceil": "\\rceil",
}

# 用户直接输入 Unicode 数学字符时的映射
UNICODE_GREEK = {
    "α": "\\alpha", "β": "\\beta", "γ": "\\gamma", "δ": "\\delta",
    "ε": "\\epsilon", "ζ": "\\zeta", "η": "\\eta", "θ": "\\theta",
    "ι": "\\iota", "κ": "\\kappa", "λ": "\\lambda", "μ": "\\mu",
    "ν": "\\nu", "ξ": "\\xi", "π": "\\pi", "ρ": "\\rho",
    "σ": "\\sigma", "τ": "\\tau", "υ": "\\upsilon", "φ": "\\phi",
    "χ": "\\chi", "ψ": "\\psi", "ω": "\\omega",
    "Γ": "\\Gamma", "Δ": "\\Delta", "Θ": "\\Theta", "Λ": "\\Lambda",
    "Ξ": "\\Xi", "Π": "\\Pi", "Σ": "\\Sigma", "Υ": "\\Upsilon",
    "Φ": "\\Phi", "Ψ": "\\Psi", "Ω": "\\Omega",
}
UNICODE_OPS = {
    "∞": "\\infty", "∂": "\\partial", "∇": "\\nabla", "≤": "\\leq",
    "≥": "\\geq", "≠": "\\neq", "±": "\\pm", "×": "\\times",
    "·": "\\cdot", "→": "\\to", "←": "\\leftarrow", "∈": "\\in",
    "⊂": "\\subset", "∪": "\\cup", "∩": "\\cap", "≈": "\\approx",
    "∑": "\\sum", "∏": "\\prod", "∫": "\\int",
}


class MathParser:
    def __init__(self, toks: list[Tok], raw: str, base: int, src: Source,
                 diag: Diagnostics):
        self.toks = toks
        self.i = 0
        self.raw = raw
        self.base = base
        self.src = src
        self.diag = diag

    def peek(self, k: int = 0) -> Tok:
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def next(self) -> Tok:
        t = self.peek()
        self.i += 1
        return t

    def line(self, tok: Tok) -> int:
        return self.src.line_of(self.base + tok.pos)

    def warn(self, msg: str, tok: Tok) -> None:
        self.diag.warning(msg, self.src.filename, self.line(tok))

    def error(self, msg: str, tok: Tok) -> None:
        self.diag.error(msg, self.src.filename, self.line(tok))

    # --- sequences ---
    def parse_top(self) -> M.MathNode:
        rows: list[list[M.MathNode]] = []
        cells: list[M.MathNode] = []
        while self.peek().kind != "end":
            cells.append(self.parse_seq({"amp", "break", "end"}))
            if self.peek().kind == "amp":
                self.next()
                continue
            if self.peek().kind == "break":
                self.next()
                rows.append(cells)
                cells = []
                continue
            break
        if cells:
            rows.append(cells)
        if not rows:
            return M.MathSequence(items=[], line=None)
        if len(rows) == 1 and len(rows[0]) == 1:
            return rows[0][0]
        return M.MathRows(rows=rows, line=self.line(self.peek()))

    def parse_seq(self, stops: set[str]) -> M.MathNode:
        items: list[M.MathNode] = []
        while self.peek().kind not in stops:
            if self.peek().kind == "end":
                break
            atom = self.parse_atom()
            if atom is None:
                continue
            atom = self.parse_scripts(atom)
            # Typst's / binds the adjacent scripted atoms. Parentheses group
            # the numerator or denominator without printing delimiters.
            while self.peek().kind == "op" and self.peek().text == "/":
                slash = self.next()
                if self.peek().kind in stops or self.peek().kind == "end":
                    self.error("分式缺少分母", slash)
                    break
                denominator = self.parse_scripts(self.parse_atom())
                if isinstance(atom, M.MathDelimited) and atom.open == "(":
                    atom = atom.body
                if isinstance(denominator, M.MathDelimited) and denominator.open == "(":
                    denominator = denominator.body
                atom = M.MathFrac(numerator=atom, denominator=denominator, line=self.line(slash))
            items.append(atom)
        if len(items) == 1:
            return items[0]
        return M.MathSequence(items=items, line=self.line(self.peek()))

    def parse_scripts(self, base: M.MathNode) -> M.MathNode:
        sub = sup = None
        while self.peek().kind == "op" and self.peek().text in ("_", "^"):
            op = self.next().text
            arg = self.parse_script_arg()
            if op == "_":
                sub = arg
            else:
                sup = arg
        if sub is None and sup is None:
            return base
        return M.MathAttach(base=base, sub=sub, sup=sup,
                            line=getattr(base, "line", None))

    def parse_script_arg(self) -> M.MathNode:
        t = self.peek()
        if t.kind == "lparen":
            self.next()
            body = self.parse_seq({"rparen"})
            if self.peek().kind == "rparen":
                self.next()
            return body
        if t.kind == "lbrace":
            self.next()
            body = self.parse_seq({"rbrace"})
            if self.peek().kind == "rbrace":
                self.next()
            return body
        atom = self.parse_atom()
        return atom if atom is not None else M.MathText(text="")

    def parse_atom(self) -> M.MathNode | None:
        t = self.peek()
        if t.kind == "num":
            self.next()
            return M.MathText(text=t.text, line=self.line(t))
        if t.kind == "str":
            self.next()
            return M.MathTextNode(text=t.text, line=self.line(t))
        if t.kind == "ident":
            self.next()
            if self.peek().kind == "lparen" and t.text in FUNCS:
                return self.parse_call(t.text, t)
            return self.ident_node(t)
        if t.kind == "lparen":
            self.next()
            body = self.parse_seq({"rparen"})
            if self.peek().kind == "rparen":
                self.next()
            return M.MathDelimited(open="(", close=")", body=body, line=self.line(t))
        if t.kind == "lbracket":
            self.next()
            body = self.parse_seq({"rbracket"})
            if self.peek().kind == "rbracket":
                self.next()
            return M.MathDelimited(open="[", close="]", body=body, line=self.line(t))
        if t.kind == "lbrace":
            self.next()
            body = self.parse_seq({"rbrace"})
            if self.peek().kind == "rbrace":
                self.next()
            return M.MathDelimited(open="\\{", close="\\}", body=body, line=self.line(t))
        if t.kind == "op":
            self.next()
            if t.text in UNICODE_OPS:
                return M.MathText(text=UNICODE_OPS[t.text], line=self.line(t))
            if t.text in OP_TOKENS:
                return M.MathText(text=OP_TOKENS[t.text], line=self.line(t))
            if t.text == "~":
                return M.MathText(text="\\ ", line=self.line(t))
            return M.MathText(text=t.text, line=self.line(t))
        if t.kind in ("rparen", "rbracket", "rbrace"):
            self.next()
            return M.MathText(text=t.text, line=self.line(t))
        # comma / semi / amp / break 意外出现在原子位置
        self.next()
        return M.MathText(text=t.text, line=self.line(t))

    def ident_node(self, t: Tok) -> M.MathNode:
        name = t.text
        if name and all(ch in UNICODE_GREEK for ch in name):
            return M.MathText(text=" ".join(UNICODE_GREEK[ch] for ch in name),
                              line=self.line(t))
        if name in GREEK:
            return M.MathText(text=GREEK[name], line=self.line(t))
        if name in SYMBOLS:
            return M.MathText(text=SYMBOLS[name], line=self.line(t))
        if name in ("quad", "thin", "med", "thick"):
            return M.MathText(text={"quad": "\\quad", "thin": "\\,",
                                    "med": "\\:", "thick": "\\;"}[name],
                              line=self.line(t))
        if len(name) > 1:
            if name in UPRIGHT:
                return M.MathText(text=f"\\operatorname{{{name}}}", line=self.line(t))
            return M.MathText(text=f"\\mathit{{{name}}}", line=self.line(t))
        return M.MathText(text=name, line=self.line(t))

    # --- calls ---
    def parse_call(self, name: str, tok: Tok) -> M.MathNode:
        assert self.peek().kind == "lparen"
        self.next()
        start = self.i
        if name == "frac":
            a = self.parse_seq({"comma", "rparen"})
            self.expect("comma")
            b = self.parse_seq({"rparen"})
            self.expect("rparen")
            return M.MathFrac(numerator=a, denominator=b, line=self.line(tok))
        if name == "sqrt":
            a = self.parse_seq({"rparen"})
            self.expect("rparen")
            return M.MathSqrt(index=None, body=a, line=self.line(tok))
        if name == "root":
            a = self.parse_seq({"comma", "rparen"})
            self.expect("comma")
            b = self.parse_seq({"rparen"})
            self.expect("rparen")
            return M.MathSqrt(index=b, body=a, line=self.line(tok))
        if name == "binom":
            a = self.parse_seq({"comma", "rparen"})
            self.expect("comma")
            b = self.parse_seq({"rparen"})
            self.expect("rparen")
            return M.MathCall(name="binom", args=[a, b], line=self.line(tok))
        if name == "cases":
            rows = self.parse_rows(stop="rparen", row_sep="comma")
            self.expect("rparen")
            return M.MathCases(rows=rows, line=self.line(tok))
        if name in ("mat", "vec"):
            delim = "("
            # 命名参数 delim:
            if self.peek().kind == "ident" and self.peek().text == "delim":
                save = self.i
                self.next()
                if self.peek().kind == "op" and self.peek().text == ":":
                    self.next()
                    d = self.next()
                    if d.kind == "str":
                        delim = d.text
                    self.expect("comma")
                else:
                    self.i = save
            rows = self.parse_rows(stop="rparen", row_sep="semi")
            self.expect("rparen")
            return M.MathMatrix(rows=rows, delim=delim, line=self.line(tok))
        if name == "lr":
            return self.parse_lr(tok)
        if name in ACCENTS:
            body = self.parse_seq({"comma", "rparen"})
            if self.peek().kind == "comma":
                self.next()
                extra = self.parse_seq({"rparen"})
                # accent(x, arrow) 形式
                body = extra
            self.expect("rparen")
            return M.MathCall(name=name, args=[body], line=self.line(tok))
        if name in ("abs", "norm", "floor", "ceil", "round"):
            body = self.parse_seq({"rparen"})
            self.expect("rparen")
            return M.MathCall(name=name, args=[body], line=self.line(tok))
        if name == "accent":
            body = self.parse_seq({"comma", "rparen"})
            self.expect("comma")
            acc = self.next()
            self.expect("rparen")
            acc_name = acc.text if acc.kind == "ident" else "hat"
            return M.MathCall(name=acc_name, args=[body], line=self.line(tok))
        if name in ("symbol", "matbold", "vecbold", "diff", "deriv", "pderiv", "trans", "inv", "diag", "real", "imag", "bold", "italic", "upright", "op", "text",
                    "cal", "bb", "frak", "sans", "mono", "bm"):
            args = self.parse_simple_args()
            return M.MathCall(name=name, args=args, line=self.line(tok))
        if name == "attach":
            args = self.parse_simple_args(max_args=3)
            return M.MathCall(name="attach", args=args, line=self.line(tok))
        if name == "script":
            args = self.parse_simple_args(max_args=1)
            return M.MathCall(name="script", args=args, line=self.line(tok))
        # 未知函数
        self.error(f"未支持的数学函数 `{name}`", tok)
        args = self.parse_simple_args()
        return M.MathCall(name=name, args=args, line=self.line(tok))

    def parse_simple_args(self, max_args: int = 0) -> list[M.MathNode]:
        args: list[M.MathNode] = []
        while self.peek().kind not in ("rparen", "end"):
            args.append(self.parse_seq({"comma", "rparen"}))
            if self.peek().kind == "comma":
                self.next()
                if max_args and len(args) >= max_args:
                    # 跳过剩余参数
                    while self.peek().kind not in ("rparen", "end"):
                        self.next()
                    break
                continue
            break
        self.expect("rparen")
        return args

    def parse_rows(self, stop: str, row_sep: str) -> list[list[M.MathNode]]:
        rows: list[list[M.MathNode]] = []
        row: list[M.MathNode] = []
        while self.peek().kind not in (stop, "end"):
            row.append(self.parse_seq({"amp", "comma", "semi", stop}))
            t = self.peek()
            if t.kind == "amp":
                self.next()
                continue
            if t.kind == row_sep:
                self.next()
                rows.append(row)
                row = []
                continue
            if t.kind in ("comma", "semi"):
                self.next()
                continue
            break
        if row:
            rows.append(row)
        return rows

    def parse_lr(self, tok: Tok) -> M.MathNode:
        # lr( (x) ) 或 lr("[", x, "]")
        args: list[M.MathNode] = []
        raw_delims: list[str] = []
        while self.peek().kind not in ("rparen", "end"):
            if self.peek().kind == "str":
                raw_delims.append(self.next().text)
            else:
                args.append(self.parse_seq({"comma", "rparen"}))
            if self.peek().kind == "comma":
                self.next()
                continue
            break
        self.expect("rparen")
        if len(raw_delims) >= 2 and args:
            return M.MathCall(name="lr-custom",
                              args=[M.MathText(text=raw_delims[0], line=self.line(tok)),
                                    args[0] if len(args) == 1 else M.MathSequence(items=args, line=None),
                                    M.MathText(text=raw_delims[1], line=self.line(tok))],
                              line=self.line(tok))
        if len(args) == 1 and isinstance(args[0], M.MathDelimited):
            return args[0]
        if len(args) == 1:
            return M.MathDelimited(open="(", close=")", body=args[0], line=self.line(tok))
        return M.MathSequence(items=args, line=self.line(tok))

    def expect(self, kind: str) -> None:
        if self.peek().kind == kind:
            self.next()
        else:
            self.error(f"公式中缺少 `{kind}`", self.peek())


# ------------------------------------------------------------------ public ---

def parse_math(raw: str, src: Source, base: int, diag: Diagnostics) -> M.MathNode:
    toks = tokenize(raw, base, src, diag)
    parser = MathParser(toks, raw, base, src, diag)
    return parser.parse_top()


# ----------------------------------------------------------------- emitter ---

def to_latex(node: M.MathNode | None) -> str:
    if node is None:
        return ""
    if isinstance(node, M.MathText):
        return node.text
    if isinstance(node, M.MathTextNode):
        return "\\text{" + escape_text(node.text) + "}"
    if isinstance(node, M.MathSequence):
        return emit_sequence(node.items)
    if isinstance(node, M.MathAttach):
        base = to_latex(node.base)
        if isinstance(node.base, (M.MathSequence,)) and len(node.base.items) > 1:
            base = "{" + base + "}"
        out = base
        if node.sub is not None:
            out += "_{" + to_latex(node.sub) + "}"
        if node.sup is not None:
            out += "^{" + to_latex(node.sup) + "}"
        return out
    if isinstance(node, M.MathFrac):
        return "\\frac{" + to_latex(node.numerator) + "}{" + to_latex(node.denominator) + "}"
    if isinstance(node, M.MathSqrt):
        if node.index is not None:
            return "\\sqrt[" + to_latex(node.index) + "]{" + to_latex(node.body) + "}"
        return "\\sqrt{" + to_latex(node.body) + "}"
    if isinstance(node, M.MathDelimited):
        return "\\left" + node.open + " " + to_latex(node.body) + " \\right" + node.close
    if isinstance(node, M.MathCases):
        rows = []
        for row in node.rows:
            rows.append(" & ".join(to_latex(c) for c in row))
        return "\\begin{cases}\n" + " \\\\\n".join(rows) + "\n\\end{cases}"
    if isinstance(node, M.MathMatrix):
        env = {"(": "pmatrix", "[": "bmatrix", "|": "vmatrix",
               "||": "Vmatrix", "\\{": "Bmatrix"}.get(node.delim, "pmatrix")
        rows = []
        for row in node.rows:
            rows.append(" & ".join(to_latex(c) for c in row))
        return "\\begin{" + env + "}\n" + " \\\\\n".join(rows) + "\n\\end{" + env + "}"
    if isinstance(node, M.MathRows):
        rows = []
        for row in node.rows:
            rows.append(" & ".join(to_latex(c) for c in row))
        return "\\begin{aligned}\n" + " \\\\\n".join(rows) + "\n\\end{aligned}"
    if isinstance(node, M.MathCall):
        return emit_call(node)
    if isinstance(node, M.MathUnknown):
        return "\\mathrm{" + escape_text(node.text) + "}"
    return ""


def emit_sequence(items: list[M.MathNode]) -> str:
    parts: list[str] = []
    for item in items:
        s = to_latex(item)
        if not s:
            continue
        parts.append(s)
    return " ".join(parts)


def emit_call(node: M.MathCall) -> str:
    n = node.name
    args = node.args
    if n in ("deriv", "pderiv") and len(args) == 2:
        op = r"\mathrm{d}" if n == "deriv" else r"\partial "
        return r"\frac{" + op + to_latex(args[0]) + "}{" + op + to_latex(args[1]) + "}"
    shortcuts = {"matbold": r"\mathbf", "vecbold": r"\boldsymbol", "diff": r"\mathrm{d}",
                 "trans": "", "inv": "", "real": r"\operatorname{Re}", "imag": r"\operatorname{Im}",
                 "diag": r"\operatorname{diag}"}
    if n in shortcuts and args:
        body = ", ".join(to_latex(arg) for arg in args)
        if n in ("real", "imag", "diag"):
            body = "(" + body + ")"
        return shortcuts[n] + "{" + body + "}" + {"trans": r"^{\mathrm{T}}", "inv": "^{-1}"}.get(n, "")
    if n == "binom" and len(args) == 2:
        return "\\binom{" + to_latex(args[0]) + "}{" + to_latex(args[1]) + "}"
    if n in ACCENTS and args:
        return ACCENTS[n] + "{" + to_latex(args[0]) + "}"
    if n == "abs" and args:
        return "\\left|" + to_latex(args[0]) + "\\right|"
    if n == "norm" and args:
        return "\\left\\|" + to_latex(args[0]) + "\\right\\|"
    if n == "floor" and args:
        return "\\left\\lfloor " + to_latex(args[0]) + " \\right\\rfloor"
    if n == "ceil" and args:
        return "\\left\\lceil " + to_latex(args[0]) + " \\right\\rceil"
    if n == "round" and args:
        return "\\left\\lfloor " + to_latex(args[0]) + " \\right\\rceil"
    if n == "bold" and args:
        rendered = to_latex(args[0])
        if rendered.startswith("\\") and " " not in rendered:
            return "\\boldsymbol{" + rendered + "}"
        return "\\mathbf{" + rendered + "}"
    if n == "bm" and args:
        return "\\boldsymbol{" + to_latex(args[0]) + "}"
    if n == "italic" and args:
        return "\\mathit{" + to_latex(args[0]) + "}"
    if n == "upright" and args:
        return "\\mathrm{" + to_latex(args[0]) + "}"
    if n == "cal" and args:
        return "\\mathcal{" + to_latex(args[0]) + "}"
    if n == "bb" and args:
        return "\\mathbb{" + to_latex(args[0]) + "}"
    if n == "frak" and args:
        return "\\mathfrak{" + to_latex(args[0]) + "}"
    if n == "sans" and args:
        return "\\mathsf{" + to_latex(args[0]) + "}"
    if n == "mono" and args:
        return "\\mathtt{" + to_latex(args[0]) + "}"
    if n == "op" and args:
        a = args[0]
        if isinstance(a, M.MathTextNode):
            return "\\operatorname{" + escape_text(a.text) + "}"
        return "\\operatorname{" + to_latex(a) + "}"
    if n == "text" and args:
        a = args[0]
        if isinstance(a, M.MathTextNode):
            return "\\text{" + escape_text(a.text) + "}"
        return "\\text{" + to_latex(a) + "}"
    if n in ("display", "inline", "limits", "script") and args:
        return to_latex(args[0])
    if n == "attach" and len(args) >= 1:
        base = args[0]
        sub = args[1] if len(args) > 1 else None
        sup = args[2] if len(args) > 2 else None
        return to_latex(M.MathAttach(base=base, sub=sub, sup=sup))
    if n == "lr-custom" and len(args) == 3:
        return ("\\left" + to_latex(args[0]) + " " + to_latex(args[1]) +
                " \\right" + to_latex(args[2]))
    if n == "mat" and node.args:
        return to_latex(M.MathMatrix(rows=[node.args], delim="("))
    # 通用回退
    rendered = ", ".join(to_latex(a) for a in args)
    return "\\operatorname{" + escape_text(n) + "}(" + rendered + ")"


def escape_text(s: str) -> str:
    out = []
    for ch in s:
        if ch in "&%$#_{}":
            out.append("\\" + ch)
        elif ch == "\\":
            out.append("\\textbackslash{}")
        elif ch == "~":
            out.append("\\textasciitilde{}")
        elif ch == "^":
            out.append("\\textasciicircum{}")
        else:
            out.append(ch)
    return "".join(out)
