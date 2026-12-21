"""Thesis-specific cross references, writing controls and graphics."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

from . import model as M

NAMES = dict(theorem="定理", lemma="引理", definition="定义", corollary="推论",
             remark="注", proposition="命题", assumption="假设", example="例",
             conjecture="猜想", axiom="公理", algorithm="算法", table="表",
             figure="图", equation="式", chapter="第", section="第")


def index_targets(blocks, positions, counters):
    """Index source order including unlabelled objects, for range compression."""
    for b in blocks:
        label = getattr(b, "label", None)
        if isinstance(b, M.Heading):
            level = b.level
            for depth in range(level+1, 7):
                counters[depth] = 0
            counters[level] += 1
            if label:
                positions[label] = (tuple(counters[k] for k in range(1, level)), counters[level])
        elif isinstance(b, M.Landscape):
            index_targets(b.blocks, positions, counters)
        elif isinstance(b, (M.Figure, M.Equation, M.Algorithm, M.Theorem, M.Table, M.SubEquations)):
            kind = b.kind if isinstance(b, M.Theorem) else type(b).__name__
            if isinstance(b, M.Equation) and (not b.numbered or b.tag):
                continue
            if isinstance(b, M.SubEquations):
                kind = "Equation"
                for i, row in enumerate(b.rows):
                    if row.label:
                        positions[row.label] = (("subeq", id(b)), i)
            key = (counters[1], kind)
            counters[key] += 1
            if label:
                positions[label] = (key, counters[key])
            if isinstance(b, M.Figure):
                for i, panel in enumerate(b.panels):
                    if panel.label:
                        positions[panel.label] = (("panel", id(b)), i)


def range_ref(keys, emitter):
    infos = [emitter.registry.lookup(key) for key in keys]
    if not keys or any(not i or i.kind != infos[0].kind for i in infos):
        emitter.diag.error("refs 需要存在且同类的标签：" + ", ".join(keys))
        return ""
    kind = infos[0].kind
    parts = []
    i = 0
    while i < len(keys):
        key, n = emitter.positions.get(keys[i], (None, 0))
        j = i
        while key is not None and j+1 < len(keys) and emitter.positions.get(keys[j+1]) == (key, n+j-i+1):
            j += 1
        cmd = r"\eqref" if kind == "equation" else r"\ref"
        part = cmd + "{" + infos[i].latex + "}"
        if j > i:
            if key[0:1] == ("panel",):
                cmd = r"\subref"
            part += "～" + cmd + "{" + infos[j].latex + "}"
        parts.append(part)
        i = j + 1
    result = "、".join(parts[:-1]) + "和" + parts[-1] if len(parts) > 1 else parts[0]
    if kind == "chapter" and infos[0].appendix:
        return "附录" + result
    return NAMES.get(kind, kind) + result + {"chapter":"章","section":"节"}.get(kind, "")


def quantity(args):
    value, unit, precision, sig = args
    precision, sig = int(precision), int(sig)
    n = Decimal(value)
    if sig > 0:
        n = n.quantize(Decimal(1).scaleb(n.adjusted()-sig+1), rounding=ROUND_HALF_UP)
    sci = n and (abs(n) < Decimal(".001") or abs(n) >= 100000 or sig > 0 and n.adjusted() >= sig)
    exponent = n.adjusted() if sci else 0
    n = n.scaleb(-exponent)
    if precision >= 0:
        n = n.quantize(Decimal(1).scaleb(-precision), rounding=ROUND_HALF_UP)
    number = format(n, "f")
    if precision < 0 and sig < 0 and "." in number:
        number = number.rstrip("0").rstrip(".")
    if sci:
        number += "e" + str(exponent)
    return number, unit


def writing(node, emitter, ctx, escape):
    kind, args = node.kind, node.args
    if kind == "refs":
        return range_ref(args, emitter)
    if kind == "qty":
        try:
            number, unit = quantity(args)
        except (ValueError, InvalidOperation):
            emitter.diag.error("qty 数值或精度无效")
            return ""
        unit = escape(unit).replace("°C", r"\degreeCelsius").replace(r"\textasciicircum{}", "^").replace("·", r"\cdot ").replace("²", "^2").replace("³", "^3")
        return r"\qty{" + number + "}{" + unit + "}"
    if kind in ("symbol", "abbr"):
        key = args[0]
        fields = emitter.terms.get("symbols" if kind == "symbol" else "abbreviations", {})
        if key not in fields:
            emitter.diag.error("未定义符号或缩略语：" + key)
            return ""
        entry = fields[key]
        emitter.used_terms.add((kind, key))
        if kind == "symbol":
            return "$" + escape(entry["symbol"]) + "$"
        scope = (ctx.chapter_key if emitter.per_chapter else "", key)
        if scope in emitter.seen:
            return escape(key)
        emitter.seen.add(scope)
        return escape(entry["zh"] + "（" + entry["en"] + "，" + key + "）")
    new = emitter.emit_inlines(node.new, ctx)
    if emitter.mode == "定稿":
        return new
    old = emitter.emit_inlines(node.old, ctx)
    title = {"todo":"待办", "added":"新增", "deleted":"删除", "replaced":"替换"}[kind]
    key = "thu-edit-" + str(len(emitter.edits)+1)
    change = old + (" → " if kind == "replaced" else "") + new
    emitter.edits.append(r"\par 第\ref{" + key + r"}章　第\pageref{" + key + "}页　" + title + "　" + change)
    mark = r"\thuEditMark{" + key + "}"
    if kind == "todo":
        return mark + r"\textcolor{red}{【待办：" + old + "】}"
    if emitter.mode == "修订":
        return mark + ((r"\textcolor{red}{\sout{" + old + "}}" if old else "") +
                (r"\textcolor{blue}{\uline{" + new + "}}" if new else ""))
    return mark + new


def glossary(emitter, escape):
    groups = defaultdict(list)
    for kind, key in emitter.used_terms:
        if kind == "symbol":
            item = emitter.terms["symbols"][key]
            mark = item["symbol"]
            group = "希腊字母" if "Α" <= mark[0] <= "ω" else "拉丁字母"
            desc = item["description"] + ("，" + item["unit"] if item["unit"] else "")
            groups[group].append(("$" + escape(mark) + "$", escape(desc)))
        else:
            item = emitter.terms["abbreviations"][key]
            groups["缩略语"].append((escape(key), escape(item["zh"] + "（" + item["en"] + "）")))
    lines = []
    for name in ("拉丁字母", "希腊字母", "缩略语"):
        if groups[name]:
            lines.append(r"\item[] \textbf{" + name + "}")
            for mark, desc in sorted(groups[name]):
                lines.append(r"\item[" + mark + "] " + desc)
    return "\n".join(lines)


def long_table(block, emitter, setup, begin, end, caption, notes, columns_head, rows, columns):
    """Keep titles and column heads on every page, and notes on the last."""
    begin = begin.replace("{tabularx}", "{xltabular}").replace("{tabular}", "{longtable}")
    end = end.replace("{tabularx}", "{xltabular}").replace("{tabular}", "{longtable}")
    info = emitter.registry.lookup(block.label) if block.label else None
    label = r"\label{" + info.latex + "}" if info else ""
    # Remove the extra strut depth of the longtable caption row.
    lines = [r"\begingroup", *setup, r"\LTpre=9.2bp", begin,
             r"\caption{" + caption + "}" + label + r"\\[-4bp]",
             r"\toprule", *columns_head, r"\endfirsthead",
             rf"\multicolumn{{{columns}}}{{c}}{{续表\thetable\quad {caption}}}\\",
             r"\toprule", *columns_head, r"\endhead", r"\bottomrule\endfoot", r"\bottomrule"]
    for mark, body in notes:
        prefix = (r"\hspace{.8em}\makebox[.7em][l]{\textsuperscript{" + mark + "}}"
                  if mark else "注：")
        lines.append(rf"\multicolumn{{{columns}}}{{@{{}}l@{{}}}}{{\small {prefix}{body}}}\\")
    return "\n".join([*lines, r"\endlastfoot", *rows, end, r"\endgroup"])


def panel_grid(block, emitter, ctx, escape_url):
    """Place measured subcaptions in a row-major grid without rasterizing panels."""
    n = block.columns
    tracks = block.tracks or [(1, "fr")] * n
    gap = block.column_gap
    row_gap = block.row_gap
    weight = sum(x for x,u in tracks if u == "fr")
    lines = [r"\begin{minipage}{" + (block.width or r"\linewidth") + "}",
             r"\setlength{\thuTrackWidth}{\dimexpr\linewidth" + ("-"+gap)*(n-1) + r"\relax}"]
    fixed = [f"{x/100:.8f}" + r"\thuTrackWidth" if u == "%" else f"{x:g}{u}"
             for x,u in tracks if u != "fr"]
    lines.append(r"\setlength{\thuAvailable}{\dimexpr\thuTrackWidth" +
                 "".join("-" + w for w in fixed) + r"\relax}")
    fi = iter(fixed)
    widths = [f"{x/weight:.8f}" + r"\thuAvailable" if u == "fr" else next(fi)
              for x,u in tracks]

    def dim(terms):
        return r"\dimexpr " + ("+".join(terms) or "0pt") + r"\relax"

    occupied = set()
    boxes = []
    cursor = 0
    for i, p in enumerate(block.panels):
        if not 1 <= p.colspan <= n or not 1 <= p.rowspan <= 26:
            emitter.diag.error("子图跨行或跨列数超出范围")
            return []
        while True:
            y, x = divmod(cursor, n)
            cursor += 1
            slots = {(r,c) for r in range(y,y+p.rowspan) for c in range(x,x+p.colspan)}
            if x+p.colspan <= n and not occupied & slots:
                break
        occupied |= slots
        box = r"\thuPanel" + chr(65+i)
        panel_width = dim(widths[x:x+p.colspan] + [gap]*(p.colspan-1))
        align = {"left":r"\raggedright", "right":r"\raggedleft"}.get(p.align, r"\centering")
        image_width = p.width or r"\linewidth"
        opts = "width=" + image_width
        if p.height:
            opts += ",height=" + p.height
            if p.fit == "contain":
                opts += ",keepaspectratio"
        img = r"\includegraphics[" + opts + "]{" + escape_url(p.image) + "}"
        if p.fit == "cover" and p.height:
            img = (r"\adjustbox{min size={" + image_width + "}{" + p.height +
                   r"},Clip*={.5\width-.5\thuCropW} {.5\height-.5\thuCropH} "
                   r"{.5\width+.5\thuCropW} {.5\height+.5\thuCropH}}{\includegraphics{"
                   + escape_url(p.image) + "}}")
        lines.extend([rf"\ifdefined{box}\else\newsavebox{{{box}}}\fi",
                      rf"\begin{{lrbox}}{{{box}}}\begin{{subfigure}}[c]{{{panel_width}}}",
                      align])
        if p.fit == "cover" and p.height:
            lines.append(r"\setlength{\thuCropW}{"+image_width+r"}\setlength{\thuCropH}{"+p.height+"}")
        lines.extend([img, r"\caption{" + emitter.emit_inlines(p.caption, ctx) + "}"])
        info = emitter.registry.lookup(p.label) if p.label else None
        if info:
            lines.append(r"\label{" + info.latex + "}")
        lines.append(r"\end{subfigure}\end{lrbox}")
        boxes.append((box, x, y, p.rowspan))

    # Set each row boundary no lower than needed by panels ending there.
    count = max(r for r,c in occupied)+1
    bottoms = ["0pt"]
    for row in range(1, count+1):
        last = bottoms[-1]
        lines.append(r"\setlength{\thuBottom}{" + last + "}")
        for box, x, y, span in boxes:
            if y+span == row:
                bottom = dim([bottoms[y], row_gap if y else "0pt", r"\ht"+box, r"\dp"+box])
                lines.append(r"\ifdim "+bottom+r">\thuBottom\setlength{\thuBottom}{"+bottom+r"}\fi")
        name = r"\thuRow" + "I"*row
        lines.append(r"\edef"+name+r"{\the\thuBottom}")
        bottoms.append(name)
    lines.append(r"\noindent\makebox[\linewidth][l]{%")
    for box, x, y, span in boxes:
        left = dim(widths[:x] + [gap]*x)
        offset = dim([bottoms[y], row_gap if y else "0pt", bottoms[y+span]])
        lines.append(r"\makebox[0pt][l]{\hspace{"+left+r"}\raisebox{\dimexpr 0pt-"+offset+
                     r"/2-\ht"+box+r"/2+\dp"+box+r"/2\relax}[0pt][0pt]{\usebox{"+box+"}}}%")
    lines.extend([r"\rule[-\thuBottom]{0pt}{\thuBottom}}",r"\end{minipage}"])
    return lines
