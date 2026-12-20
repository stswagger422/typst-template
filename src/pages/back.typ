#import "../styles/fonts.typ": 字号

#let closing-pages(字体, others) = {
  // 致谢

  heading(numbering: none, outlined: true, "致　谢")
  others.致谢

  // 声明

  heading(numbering: none, outlined: true, "声　明")
  [
    #others.声明
    #v(3em)
    #set align(right)
    签　名：\_\_\_\_\_\_\_\_\_\_\_\_　日　期：\_\_\_\_\_\_\_\_\_\_\_\_
  ]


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
      set text(字号.小四, font: 字体.黑体, weight: "medium")
      v(24pt)
      it.body
    }
    set enum(
      numbering: "[1]",
      indent: 0em,
      body-indent: 1em,
      number-align: start + top,
    )
    others.简历和成果

    // 指导教师评语
    heading(numbering: none, outlined: true, "指导教师评语")
    others.指导教师评语

    // 答辩委员会决议书
    heading(numbering: none, outlined: true, "答辩委员会决议书")
    others.答辩委员会决议书
  }
}
