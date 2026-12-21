#import "../styles/fonts.typ": 字号

#let closing-pages(字体, others, confidential: false) = {
  // 致谢

  heading(numbering: none, outlined: true, "致　谢")
  others.致谢

  // 声明

  heading(numbering: none, outlined: true, "声　明")
  {
    set par(leading: 9pt, spacing: 9pt)
    v(13.55pt)
    if confidential { others.涉密声明 } else { others.声明 }
    v(if confidential { 75pt } else { 48pt })
    set text(13pt)
    set par(first-line-indent: 0pt)
    let rule(w) = move(dy: 12pt, line(length: w, stroke: 0.5pt))
    pad(right: if confidential { 25pt } else { 5pt }, align(right, grid(columns: (52pt, 78pt, 52pt, 65pt),
      [签　名：], rule(78pt), [日　期：], rule(65pt))))
  }

  // 简历、成果

  heading(numbering: none, outlined: true, "个人简历、在学期间完成的相关学术成果")
  {
    set heading(outlined: false)
    show heading.where(level: 2): it => {
      set align(center)
      set text(字号.四号, font: 字体.黑体, weight: "medium")
      v(24pt)
      it.body
      v(6pt)
    }
    show heading.where(level: 3): it => {
      set par(first-line-indent: 0em)
      set align(left)
      set text(字号.四号, font: 字体.黑体, weight: "medium")
      v(24pt)
      let parts = it.body.at("children", default: (it.body,))
      if parts.all(part => part.has("text")) {
        parts.map(part => part.text).join().replace(regex("[:：]+$"), "") + "："
      } else { it.body }
    }
    let results = counter("thu-results")
    results.update(0)
    show enum: it => context {
      let start = results.get().first() + 1
      set par(first-line-indent: 0pt)
      for (i, item) in it.children.enumerate() {
        grid(columns: (1cm, 1fr), inset: (y: 4pt), numbering("[1]", start + i), item.body)
      }
      results.update(start - 1 + it.children.len())
    }
    set enum(
      numbering: "[1]",
      indent: 0em,
      body-indent: 1em,
      number-align: start + top,
    )
    others.简历和成果

    // 指导教师评语
    for name in ("指导教师评语", "指导小组评语", "联合指导教师评语", "评审小组评语") {
      let review = others.at(name, default: [])
      if review != [] and review != none {
        heading(numbering: none, outlined: true, name)
        review
      }
    }

    // 答辩委员会决议书
    heading(numbering: none, outlined: true, "答辩委员会决议书")
    others.答辩委员会决议书
  }
}
