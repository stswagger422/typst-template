#import "../styles/fonts.typ": *
#import "../numbering.typ": *

#let listoffigures(title: "插图清单", kind: image, 字体: Win字体) = {
  if title != none { heading(title, numbering: none, outlined: true) }
  set text(字号.小四, font: 字体.宋体)
  set par(leading: 8pt, spacing: 0pt, first-line-indent: 0pt)
  context {
    for el in query(figure.where(kind: kind).after(here())) {
      if el.caption == none or not el.outlined { continue }
      let loc = el.location()
      let label = if kind == image { "图" } else if kind == table { "表" } else { "代码" }
      let prefix = label + chinesenumbering(
        chaptercounter.at(loc).first(),
        counter(figure.where(kind: kind)).at(loc).first(),
        location: loc,
      )
      link(loc, block(above: 0pt, below: 0pt, inset: (y: 4pt), grid(
        columns: (auto, 1fr, auto), column-gutter: 0.5em,
        prefix, [#el.caption.body #box(width: 1fr, repeat[.])], str(counter(page).at(loc).first()),
      )))
    }
  }
}

#let contents-pages(字体, depth, figures, tables, combined, code) = {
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
  outline(title: "目　录", depth: depth, indent: 1em)
  if combined and figures and tables {
    listoffigures(title: "插图和附表清单", 字体: 字体)
    listoffigures(title: none, kind: table, 字体: 字体)
  } else {
    if figures { listoffigures(字体: 字体) }
    if tables { listoffigures(title: "附表清单", kind: table, 字体: 字体) }
  }
  if code { listoffigures(title: "代码清单", kind: "code", 字体: 字体) }
}
