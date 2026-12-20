#import "../styles/fonts.typ": 字号

#let committee(字体, group, reviewers, defense) = {
  set align(top + center)
  set text(字号.小四, font: 字体.宋体)
  set par(first-line-indent: 0pt, spacing: 0pt, leading: 8pt)
  let section(title, columns, names) = {
    block(above: 0pt, below: 0pt, inset: (top: 24pt, bottom: 6pt), text(字号.四号, font: 字体.黑体, title))
    if names != () {
      grid(columns: columns, inset: (y: 4pt), align: center + horizon, ..names)
    } else if title == "公开评阅人名单" {
      [无（全隐名评阅）]
    }
  }
  let title = if group == () { "学位论文公开评阅人和答辩委员会名单" } else { "学位论文指导小组、公开评阅人和答辩委员会名单" }
  block(above: 0pt, below: 0pt, inset: (top: 24pt, bottom: 18pt), text(字号.三号, font: 字体.黑体, title))
  if group != () { section("指导小组名单", (20%, 20%, 60%), group) }
  section("公开评阅人名单", (20%, 20%, 60%), reviewers)
  section("答辩委员会名单", (20%, 20%, 20%, 40%), defense)
}
