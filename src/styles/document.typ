#let citation-style = state("thu-cite-style", "上标")
#import "fonts.typ": *
#import "../numbering.typ": *

#let numbered-document(字体, doc) = {
  equation-label-font.update(字体.宋体)
  set heading(numbering: chinesenumbering)
  set figure(numbering: n => context object-number(here(), "figure", n))
  show figure.where(kind: table): set figure(numbering: n => context object-number(here(), "table", n))
  set math.equation(numbering: n => context {
    set text(font: 字体.宋体)
    display-tag(object-number(here(), "equation", n, suffix: equation-suffix.get()))
  })
  doc
}

#let apply_base_style(字体, doc) = {
  set text(
    字号.小四,
    font: 字体.宋体,
    lang: "zh",
    cjk-latin-spacing: auto,
    overhang: false,
    top-edge: 0.8em,
    bottom-edge: -0.2em,
  )
  set par(
    first-line-indent: (amount: 2em, all: true),
    justify: true,
    leading: 8pt, // 12pt字号 + 8pt行间距 = 20pt固定行距 (符合指南要求)
    spacing: 8pt,
  )

  // ThuThesis 的 Windows 宋体方案使用 AutoFakeBold=3。仅加粗中文和
  // 中文标点，英文及数字沿用真实粗体字形，避免给 Times Bold 重复描边。
  show text.where(weight: "bold").or(strong): it => {
    show regex("[\p{script=Han}\u{3000}-\u{303f}\u{ff01}-\u{ff60}“”‘’—…]+"): run => context {
      if text.font.any(f => f in ("simsun", "simhei")) and text.stroke == none {
        text(stroke: 0.03em + text.fill, run)
      } else { run }
    }
    it
  }

  show math.equation: set text(font: 字体.at("数学", default: "Cambria Math"), size: 12pt)
  // 12 pt 单倍行框按 14.4 pt。Typst 合并相邻块的弱间距，连续公式需保留
  // 14.4 + 6 + 6 = 26.4 pt 的基线距。较高的分式按实际内容继续撑开。
  let display-gap = 6pt
  let half-leading = (20pt - 12pt) / 2
  let outside = display-gap + half-leading
  let padding = (14.4pt - 12pt + 2 * display-gap - outside) / 2
  show math.equation.where(block: true): set block(above: outside, below: outside, inset: (y: padding))
  show figure.caption: set figure.caption(separator: h(1em))

  // 脚注样式
  // 严格遵循《写作指南》第 9 页要求：
  // 1. 序号使用 ①...⑩
  // 2. 脚注处序号为正文（非上标），与内容空半个汉字符
  // 3. 小五号宋体，单倍行距，悬挂缩进 1.5 字符
  set footnote(numbering: "①")
  set super(typographic: false, size: 0.73em, baseline: -0.36em)
  set sub(typographic: false, size: 0.73em, baseline: 0.18em)
  set footnote.entry(separator: line(length: 30%, stroke: 0.4pt), gap: 4pt)
  show footnote.entry: it => {
    set text(字号.小五, font: 字体.宋体, bottom-edge: 0pt)
    set par(leading: 2pt, spacing: 0pt, first-line-indent: 0pt, hanging-indent: 1.5em)
    context {
      let num = numbering("①", ..counter(footnote).at(it.note.location()))
      // 使用 grid 实现悬挂缩进 and 间距
      grid(
        columns: (1.5em, 1fr),
        column-gutter: 0em,
        // 间距已包含在 1.5em 中 (1em 序号 + 0.5em 空格)
        num, it.note.body,
      )
    }
  }

  // 参考文献样式
  // 严格遵循《写作指南》第 20-21 页要求：
  // 1. 五号宋体 (10.5pt)
  // 2. 固定行距 16pt (leading = 16pt - 10.5pt = 5.5pt)
  // 3. 条目间距为基线补偿 5.5pt 加段前 3pt
  // 4. 由文献网格分隔编号与正文
  show bibliography: set text(字号.五号, font: 字体.宋体, top-edge: 0.8em, bottom-edge: -0.2em)
  show bibliography: set grid(row-gutter: 8.5pt, column-gutter: 0pt)
  show bibliography: it => {
    show grid.cell.where(x: 0): cell => box(width: 1cm - 0.65em, cell)
    it
  }
  show bibliography: set par(
    leading: 5.5pt,
    spacing: 8.5pt,
    first-line-indent: 0pt,
  )

  show figure: it => [
    #set align(center)
    #if not it.has("kind") {
      it
    } else if it.kind in ("subfigure", "appref") or it.kind in numbered-kinds {
      it.body
    } else if it.kind == image {
      set par(first-line-indent: 0pt, spacing: 0pt, leading: 2.2pt)
      it.body
      if it.caption != none {
        block(above: 0pt, below: 0pt, inset: (top: 6pt, bottom: 12pt), text(11pt, it.caption))
      }
    } else if it.kind == table {
      set text(11pt)
      show table: set text(top-edge: 11.1pt, bottom-edge: -4.5pt)
      show table: set par(leading: 0pt)
      set table(inset: (x: 1em, y: 3pt))
      set par(first-line-indent: 0pt, spacing: 0pt, leading: 2.2pt)
      if it.caption != none {
        block(above: 0pt, below: 0pt, inset: (top: 12pt, bottom: 6pt), sticky: true, it.caption)
      }
      it.body
    } else if it.kind == "code" {
      [
        #set text(11pt)
        代码#it.caption
      ]
      it.body
    } else {
      it
    }
  ]

  show ref: it => context {
    if it.element == none {
      // Keep citations as is
      it
    } else {
      // Remove prefix spacing
      h(0em, weak: true)

      let el = it.element
      let el_loc = el.location()
      if el.func() == math.equation {
        equation-ref(el_loc, equation-number(el), prefix: true)
      } else if el.func() == figure {
        // Handle figures
        if el.kind in numbered-kinds {
          link(el_loc, [#(if el.kind == "algorithm" { "算法" } else { el.kind })~#statement-no(el)])
        } else if el.kind == "appref" {
          let ref = link(el_loc, (el.numbering)(1))
          if citation-style.at(el_loc) == "行内" { ref } else { super(ref) }
        } else if el.kind == "subfigure" {
          let parent = query(figure.where(kind: image).before(el_loc)).last().location()
          let num = chinesenumbering(chaptercounter.at(parent).first(), imagecounter.at(parent).first(), location: parent, kind: "figure")
          // 子图以西文右括号结束，Typst 不会像数字后那样自动补中西文间距。
          link(el_loc, box([图~#num#((el.numbering)(1))])) + h(0.25em, weak: true)
        } else if el.kind in (image, table, "code") {
          let (prefix, count, kind) = if el.kind == image { ("图", imagecounter, "figure") }
            else if el.kind == table { ("表", tablecounter, "table") }
            else { ("代码", rawcounter, none) }
          let num = chinesenumbering(chaptercounter.at(el_loc).first(), count.at(el_loc).first(),
            location: el_loc, kind: kind)
          link(el_loc, [#prefix~#num])
        }
      } else if el.func() == heading {
        // Handle headings
        if el.level == 1 {
          link(el_loc, chinesenumbering(..counter(heading).at(el_loc), location: el_loc))
        } else {
          let number = chinesenumbering(..counter(heading).at(el_loc), location: el_loc)
          link(el_loc, box([第~#number~节]))
        }
      }

      // Remove suffix spacing
      h(0em, weak: true)
    }
  }

  show emph: it => text(font: 字体.楷体, style: "italic", it.body)
  // 等宽西文按 0.8 em 排版，中文保留所在段落字号，避免回退到隶书。
  show raw: set text(font: 字体.代码 + 字体.宋体)
  show raw.where(block: false): it => {
    for token in it.text.matches(regex("[ -~]+|[^ -~]+")) {
      if token.text.contains(regex("^[ -~]")) {
        text(font: 字体.代码, token.text)
      } else { text(font: 字体.宋体, size: 1.25em, token.text) }
    }
  }

  doc
}

#let heading_helper(it, size, above, below) = context {
  // 分项样张的标题行框包含字体上下留白；段前、段后仍按指南单独设置。
  let fixed = it.level == 1 and it.numbering == none
  let list-page = fixed and it.body in ([目　录], [插图清单], [附表清单], [插图和附表清单], [公式清单], [参考文献])
  let ascent = if list-page { 8.7pt } else { 3.35pt }
  let descent = if fixed and it.body == [参考文献] { 11pt } else if list-page { 9pt } else if fixed { 7.1pt } else { 0pt }
  // 节标题与正文均使用 20 pt 基线网格。正文的 8 pt leading 在段落边界
  // 不参与排版，标题两侧各补半个行间距。相邻标题的段距取较大值。
  let section = it.level > 1
  let body-half = (20pt - 字号.小四) / 2
  let baseline = 0.8 * 字号.小四 + body-half
  // 连续节标题之间没有正文行框，不能再次补正文的半行距。
  let stacked = if section {
    let prior = query(selector(heading).or(par).or(figure).or(math.equation)
      .before(it.location(), inclusive: false)).at(-1, default: none)
    prior != none and prior.func() == heading and prior.level > 1
  } else { false }
  set text(size,
    top-edge: if section { baseline } else { 0.8em + ascent },
    bottom-edge: if section { baseline - 20pt } else { -0.2em - descent },
  )
  set par(leading: if section { 0pt } else { 0.2em }, spacing: 0pt)
  block(
    above: if stacked { above } else if section { above + body-half } else { 0pt },
    below: if fixed { 0pt } else { below + body-half },
    inset: (top: if section { 0pt } else { above }, bottom: if fixed { below } else { 0pt }),
    sticky: true, {
    if it.numbering != none {
      context counter(heading).display()
      h(1em)
    }
    it.body
  })
}

#let heading_style_handler(it, 字体, is_full_thesis: false, pagebreakToRight: () => {}) = {
  set text(font: 字体.黑体, weight: "medium")
  set par(first-line-indent: 0em)

  if it.level == 1 {
    if is_full_thesis {
      // 一级标题：三号黑体，居中，段前24pt，段后18pt
      if it.numbering != none {
        pagebreakToRight()
      } else {
        pagebreak(weak: true)
      }


      if it.numbering != none {
        chaptercounter.step()
      }

      // 重置图表公式计数器
      footnotecounter.update(())
      imagecounter.update(())
      tablecounter.update(())
      rawcounter.update(())
      equationcounter.update(())
      for kind in numbered-kinds { counter(figure.where(kind: kind)).update(0) }
    }

    set align(center)
    // v(24pt)
    heading_helper(it, 字号.三号, 24pt, 18pt)
  } else if it.level == 2 {
    // 二级标题：四号黑体，左对齐，段前24pt，段后6pt
    heading_helper(it, 字号.四号, 24pt, 6pt)
  } else if it.level == 3 {
    // 三级标题：中四黑体，左对齐，段前12pt，段后6pt
    heading_helper(it, 字号.中四, 12pt, 6pt)
  } else {
    // 四级及以下标题：小四黑体
    heading_helper(it, 字号.小四, 12pt, 6pt)
  }
}

#let numeric-citation(it) = {
  // CSL 为每个序号和分隔符分别生成 super，保留原序号的超链接。
  show super: part => {
    let value = part.body.at("text", default: "")
    if value == "–" {
      show "–": "-"
      part
    } else if value == "," {
      context {
        let left = query(selector(<thu-csl-token>).before(here())).at(-1, default: none)
        let right = query(selector(<thu-csl-token>).after(here())).at(0, default: none)
        if left != none and right != none and left.value.contains(regex("^[0-9]+$")) and right.value.contains(regex("^[0-9]+$")) and int(right.value) == int(left.value) + 1 {
          show ",": "-"
          part
        } else { part }
      }
    } else {
      [#metadata(value)<thu-csl-token>]
      part
    }
  }
  it
  if it.supplement != none { super(it.supplement) }
}

#let math-style(style, citation, bib-style, doc) = {
  show cite: it => if bib-style == "gb-7714-2015-numeric" and it.form == "normal" and it.style == auto { numeric-citation(it) } else { it }
  citation-style.update(citation)
  show cite: set super(typographic: false, size: 1em, baseline: 0pt) if citation == "行内"
  show math.equation: eq => {
    show regex("[Α-Ω]"): it => if style == "TeX" { math.upright(it) } else { math.italic(it) }
    show "∂": it => if style == "TeX" { math.italic(it) } else { math.upright(it) }
    show "≤": it => if style == "GB" { sym.lt.eq.slant } else { it }
    show "≥": it => if style == "GB" { sym.gt.eq.slant } else { it }
    show "…": it => if style == "GB" { sym.dots.h.c } else { it }
    show "ℜ": it => if style == "TeX" { it } else { math.op("Re") }
    show "ℑ": it => if style == "TeX" { it } else { math.op("Im") }
    show "∫": it => if style == "ISO" { math.limits(it) } else { it }
    eq
  }
  doc
}
