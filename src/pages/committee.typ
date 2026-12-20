#import "../styles/fonts.typ": 字号

#let committee(字体, group, reviewers, defense) = {
  set align(top + center)
  set text(字号.小四, font: 字体.宋体)
  set par(first-line-indent: 0pt, spacing: 0pt, leading: 8pt)
  let section(title, columns, names) = {
    set par(leading: 6pt)
    block(above: 0pt, below: 0pt, inset: (top: 27pt, bottom: 9.6pt), text(字号.四号, font: 字体.黑体, title))
    set par(leading: 8pt)
    if names != () {
      grid(columns: columns, inset: (y: 4pt), align: center + horizon, ..names)
    } else if title == "公开评阅人名单" {
      [无（全隐名评阅）]
    }
  }
  let title = if group == () { "学位论文公开评阅人和答辩委员会名单" } else { "学位论文指导小组、公开评阅人和答辩委员会名单" }
  block(above: 0pt, below: 0pt, inset: (top: 27.4pt, bottom: 21.3pt), text(字号.三号, font: 字体.黑体, title))
  if group != () { section("指导小组名单", (17%, 24%, 59%), group) }
  section("公开评阅人名单", (17%, 24%, 59%), reviewers)
  section("答辩委员会名单", (16%, 22%, 30%, 32%), defense)
}

// 03 号通用授权样张，正文固定 26 磅，三段各缩进两字。
#let authorization(字体, body) = {
  set align(top + left)
  set par(first-line-indent: 0pt, spacing: 0pt)
  block(width: 100%, above: 0pt, below: 0pt, inset: (top: 40.5pt, bottom: 47.7pt), align(center,
    text(22pt, font: 字体.黑体)[关于学位论文使用授权的说明]))
  {
    set text(14pt, font: 字体.宋体)
    set par(justify: true, leading: 12pt, spacing: 12pt, first-line-indent: (amount: 2em, all: true))
    body
  }
  v(32pt)
  let rule(w) = move(dy: 11pt, line(length: w, stroke: 0.5pt))
  pad(left: 43pt, grid(
    columns: (60pt, 90pt, 49pt, 60pt, 84pt),
    row-gutter: 17pt,
    [作者签名：], rule(90pt), [], [导师签名：], rule(84pt),
    [日　　期：], rule(90pt), [], [日　　期：], rule(84pt),
  ))
}
