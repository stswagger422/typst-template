#import "numbering.typ": chaptercounter, appendixcounter

#let terms-db = json("../matter/terms.json")
#let writing = state("thu-writing", (mode: "定稿", scope: "全文"))
#let writing-options(mode, scope) = {
  let actual = sys.inputs.at("mode", default: mode)
  assert(actual in ("定稿", "草稿", "修订"))
  assert(scope in ("全文", "每章"))
  writing.update((mode: actual, scope: scope))
}

#let term-use(kind, key) = [#metadata((kind: kind, key: key))<thu-term>]
#let symbol(key) = {
  let item = terms-db.symbols.at(key)
  term-use("symbol", key)
  math.equation(math.italic(item.symbol))
}

#let abbr(key) = {
  let item = terms-db.abbreviations.at(key)
  term-use("abbr", key)
  context {
    let scope = if writing.get().scope == "每章" {
      str(appendixcounter.get().first()) + "-" + str(chaptercounter.get().first())
    } else { "all" }
    let seen = state("thu-abbr-" + scope + "-" + key, false)
    if not seen.get() { [#(item.zh)（#(item.en)，#key）] } else { key }
    seen.update(true)
  }
}

#let auto-notation() = context {
  let used = query(<thu-term>).map(el => el.value)
  let keys = used.filter(t => t.kind == "symbol").map(t => t.key).dedup()
  let symbols = keys.map(k => terms-db.symbols.at(k)).sorted(key: x => lower(x.symbol))
  let abbrs = used.filter(t => t.kind == "abbr").map(t => t.key).dedup().sorted()
  set par(first-line-indent: 0pt, leading: 8pt, spacing: 0pt)
  let group(title, rows) = if rows.len() > 0 {
    block(above: 10pt, below: 6pt, sticky: true, strong(title))
    grid(columns: (8em, 1fr), inset: (y: 4pt), ..rows.flatten())
  }
  for greek in (false, true) {
    let rows = symbols.filter(x => x.symbol.contains(regex("^[Α-ω]")) == greek).map(x =>
      (math.equation(math.italic(x.symbol)), x.description + if x.unit == "" { "" } else { "，" + x.unit }))
    group(if greek { "希腊字母" } else { "拉丁字母" }, rows)
  }
  group("缩略语", abbrs.map(k => {
    let item = terms-db.abbreviations.at(k)
    (k, item.zh + "（" + item.en + "）")
  }))
}

#let decimal-text(value, precision) = {
  if precision == none { return str(value) }
  assert(precision >= 0 and precision <= 12)
  let n = calc.round(float(value) * calc.pow(10, precision))
  let raw = str(int(calc.abs(n)))
  raw = "0" * calc.max(0, precision + 1 - raw.len()) + raw
  (if n < 0 { "-" } else { "" }) + if precision == 0 { raw } else {
    raw.slice(0, -precision) + "." + raw.slice(-precision)
  }
}

#let qty(value, unit, precision: none, sig: none) = {
  let x = float(value)
  assert(sig == none or (sig >= 1 and sig <= 12 and precision == none),
    message: "有效位数须为 1–12，不能与小数位同时指定")
  let exponent = if x == 0 { 0 } else { calc.floor(calc.log(calc.abs(x), base: 10) + 1e-12) }
  let sci = x != 0 and (exponent < -3 or exponent >= 5 or (sig != none and exponent >= sig))
  let digits = if sig == none { precision } else { calc.max(0, sig - 1 - if sci { 0 } else { exponent }) }
  let number = if sci { calc.round(x / calc.pow(10, exponent), digits: 12) } else { value }
  if sci and digits != none and calc.abs(calc.round(number, digits: digits)) >= 10 {
    exponent += 1
    number /= 10
  }
  box({
    let rendered = decimal-text(number, digits)
    rendered
    if sci { [ × 10#super(str(exponent))] }
    if unit != "" {
      h(0.25em)
      text(style: "normal", unit.replace("^2", "²").replace("^3", "³"))
    }
  })
}

#let edit(kind, old, new) = context {
  let mode = writing.get().mode
  if mode == "定稿" {
    if kind == "TODO" and "audit" in sys.inputs { [#metadata((kind: kind, old: old, new: new))<thu-edit>] }
    new
  }
  else {
    [#metadata((kind: kind, old: old, new: new))<thu-edit>]
    if kind == "TODO" { text(fill: rgb("#a03413"))[【待办：#old】] }
    else if mode == "修订" {
      text(fill: red, strike(old))
      text(fill: blue, underline(new))
    } else { new }
  }
}
#let todo(body) = edit("TODO", body, [])
#let added(body) = edit("新增", [], body)
#let deleted(body) = edit("删除", body, [])
#let replaced(old, new) = edit("替换", old, new)

#let edit-summary() = context {
  let entries = query(<thu-edit>)
  if entries.len() > 0 and writing.get().mode != "定稿" {
    heading(numbering: none, outlined: false, [待办与修订汇总])
    for el in entries {
      let loc = el.location()
      let data = el.value
      let chapter = chaptercounter.at(loc).first()
      let page = counter(page).at(loc).first()
      par(link(loc, [第#chapter 章　第#page 页　#(data.kind)　#(data.old)#if data.kind == "替换" [ → ]#(data.new)]))
    }
  }
}

#let matbold(x) = math.bold(math.upright(x))
#let vecbold(x) = math.bold(math.italic(x))
#let diff(x) = $dif #x$
#let deriv(x,t) = $frac(dif #x, dif #t)$
#let pderiv(x,t) = $frac(partial #x, partial #t)$
#let trans(x) = $#x^upright(T)$
#let inv(x) = $#x^(-1)$
#let norm = math.norm
#let diag(..xs) = $op("diag") (#(xs.pos().join([, ])))$
#let real(x) = $op("Re") (#x)$
#let imag(x) = $op("Im") (#x)$

// 导出布局位置给本地检查工具。仅在 typst query --input audit=yes 时启用。
#let audit-data() = context {
  let rows = ()
  let push(kind, loc, key: "", detail: "") = {
    (kind: kind, page: loc.page(), y: loc.position().y.pt(), key: key, detail: detail)
  }
  for h in query(heading) {
    let kind = if h.level == 1 and h.numbering != none {
      if appendixcounter.at(h.location()).first() == 50 { "appendix" } else { "chapter" }
    } else if h.level == 1 { "part" } else { "heading" }
    rows.push(push(kind, h.location(), key: str(h.at("label", default: label("none")))))
  }
  for f in query(figure) {
    let kind = if f.kind == image { "figure" } else if f.kind == table { "table" } else { str(f.kind) }
    rows.push(push(kind, f.location(), key: if f.has("label") { str(f.label) } else { "" }))
  }
  for e in query(math.equation.where(block: true)) {
    rows.push(push("equation", e.location(), key: if e.has("label") { str(e.label) } else { "" }))
  }
  for c in query(cite) { rows.push(push("cite", c.location(), key: str(c.key))) }
  for r in query(ref) {
    rows.push(push("ref", r.location(), key: str(r.target)))
  }
  for item in query(selector(heading).or(figure).or(math.equation)) {
    if item.has("label") { rows.push(push("label", item.location(), key: str(item.label))) }
  }
  for m in query(<thu-term>) {
    rows.push(push(m.value.kind, m.location(), key: m.value.key))
  }
  for m in query(<thu-edit>) {
    rows.push(push(m.value.kind, m.location(), detail: repr(m.value.old) + " → " + repr(m.value.new)))
  }
  for m in query(<thu-range>) {
    for key in m.value { rows.push(push("ref", m.location(), key: str(key))) }
  }
  [#metadata(rows)<thu-audit>]
}
#let ddot(x) = math.accent(x, "̈")
