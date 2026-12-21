#import "../styles/fonts.typ": *
#import "../numbering.typ": *

#let listoffigures(title: "插图清单", kind: image, 字体: Win字体, include-appendix: false) = {
  if title != none { heading(title, numbering: none, outlined: true) }
  set text(字号.小四, font: 字体.宋体)
  set par(leading: 8pt, spacing: 0pt, first-line-indent: 0pt)
  context {
    for el in query(figure.where(kind: kind).after(here())) {
      if el.caption == none or not el.outlined { continue }
      let loc = el.location()
      if not include-appendix and appendixcounter.at(loc).first() == 50 { continue }
      let label = if kind == image { "图" } else if kind == table { "表" } else { "代码" }
      let prefix = label + chinesenumbering(
        chaptercounter.at(loc).first(),
        counter(figure.where(kind: kind)).at(loc).first(),
        location: loc, kind: if kind == table { "table" } else { "figure" },
      )
      link(loc, block(above: 0pt, below: 0pt, inset: (y: 4pt), grid(
        columns: (auto, 1fr, auto), column-gutter: 0.5em,
        prefix, [#el.caption.body #box(width: 1fr, repeat[.])], str(counter(page).at(loc).first()),
      )))
    }
  }
}

#let contents-pages(字体, depth, figures, tables, combined, code, equations, include-appendix) = {
  let listing = listoffigures.with(include-appendix: include-appendix)
  set par(leading: 8pt, spacing: 0pt, first-line-indent: 0pt)
  show outline.entry: it => {
    set text(字号.小四, font: 字体.宋体)
    let title(body) = if it.level == 1 { text(font: 字体.黑体, body) } else { body }
    let prefix = if it.level == 1 and it.element.numbering != none {
      let loc = it.element.location()
      chinesenumbering(counter(heading).at(loc).first(), location: loc)
    } else { it.prefix() }
    block(above: 0pt, below: 0pt, inset: (y: 4pt), it.indented(
      if prefix == none { none } else { title(prefix) },
      [#title(it.body())#box(width: 1fr, it.fill)#it.page()],
      gap: 1em,
    ))
  }
  heading(numbering: none, outlined: true, [目　录])
  outline(title: none, depth: depth, indent: 1em)
  if combined and figures and tables {
    listing(title: "插图和附表清单", 字体: 字体)
    listing(title: none, kind: table, 字体: 字体)
  } else {
    if figures { listing(字体: 字体) }
    if tables { listing(title: "附表清单", kind: table, 字体: 字体) }
  }
  if code { listing(title: "代码清单", kind: "code", 字体: 字体) }
  if equations {
    heading("公式清单", numbering: none, outlined: true)
    context {
      for eq in query(math.equation.where(block: true)) {
        let loc = eq.location()
        if eq.numbering == none or (not include-appendix and appendixcounter.at(loc).first() == 50) { continue }
        link(loc, block(above: 0pt, below: 0pt, inset: (y: 4pt), [
          式#equation-number(eq) #box(width: 1fr, repeat[.]) #counter(page).at(loc).first()
        ]))
      }
    }
  }
}
