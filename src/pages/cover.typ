#import "../styles/fonts.typ": 字号
#import "../numbering.typ": chinesenumber
#import "@preview/a2c-nums:0.0.1": int-to-cn-simple-num

#let scatterChars(str, width: none) = {
  set align(left)
  if width == none {
    str
  } else {
    box(
      width: width,
      stack(
        dir: ltr,
        ..str.clusters().map(x => [#x]).intersperse(1fr),
      ),
    )
  }
}

#let supervisor(value) = {
  let parts = value.trim().split(regex("\s+"))
  if parts.len() == 2 and parts.first().clusters().len() <= 4 {
    scatterChars(parts.first(), width: 4em) + h(1em) + parts.last()
  } else {
    value
  }
}

#let cover-zh(字体, 论文题目, 副标题, 院系, 学位类型, 专业, 作者名, 导师, 副导师, 日期) = {
    // 设置封面页边距：上6cm, 下6cm, 左4cm, 右4cm (默认符合 202605 指南)
    set page(margin: (top: 6cm, bottom: 6cm, left: 4cm, right: 4cm))
    set align(top)
    set par(spacing: 1em, leading: 0.25em)
    v(5pt)
    text(字号.一号, font: 字体.黑体)[#论文题目]

    v(7pt)
    text(字号.三号, font: 字体.宋体, tracking: 1pt)[（#副标题）]

    set text(字号.三号, font: 字体.仿宋)

    set align(bottom)
    let coverInfoKeyWidth = 5em
    grid(
      rows: 12pt,
      columns: (5em, 2em, auto),
      row-gutter: 1.2em,
      scatterChars("培养单位", width: coverInfoKeyWidth), h(0.5em) + "：", scatterChars(院系),

      ..(if 专业 == "" { () } else {
        (scatterChars(if 学位类型 == "学术" { "学科" } else { "专业领域" }, width: coverInfoKeyWidth), h(0.5em) + "：", scatterChars(专业))
      }),

      scatterChars(if 学位类型 == "专业" { "申请人" } else { "研究生" }, width: coverInfoKeyWidth), h(0.5em) + "：", scatterChars(作者名, width: 4em),

      scatterChars("指导教师", width: coverInfoKeyWidth), h(0.5em) + "：", supervisor(导师),

      ..(if 副导师 == none { () } else {
        (scatterChars("副指导教师", width: coverInfoKeyWidth), h(0.5em) + "：", supervisor(副导师))
      }),
    )

    v(55pt)
    text(字号.三号, font: 字体.宋体)[
      #str(int-to-cn-simple-num(日期.year()) + "年" + chinesenumber(日期.month(), standalone: true) + "月")
    ]
    v(15pt)
  }

#let cover-en(字体, 论文题目_英, 文章类型, 学位类型, 英文学位名, 专业_英, 作者_英, 导师_英, 副导师_英, 日期) = [
    #set page(margin: (top: 5.5cm, bottom: 5cm, x: 3.6cm))
    //#place(rect( width: 100%,height: 100%,)) //显示页边距
    #set align(top + center)
    #[
      #v(5pt)
      #set par(spacing: 0.7em)
      #set text(20pt, font: 字体.黑体)
      #strong[#论文题目_英]
    ]

    #set align(bottom)
    #set text(字号.三号, font: 字体.宋体)
    #set par(spacing: 1.02em)

    #文章类型 submitted to

    *Tsinghua University*

    in partial fulfillment of the requirement

    #if 学位类型 == "专业" [for the professional degree of] else [for the degree of]

    #text(font: 字体.黑体)[*#英文学位名*]

    #if 专业_英 != "" [
      in

      #text(font: 字体.黑体)[*#专业_英*]
    ]

    \

    #text(font: 字体.黑体)[by]

    #text(font: 字体.黑体)[*#作者_英*]

    \

    #text(字号.小三)[
      #grid(
        columns: (auto, 1em, auto),
        align: (right, left, left),
        [#文章类型 Supervisor], ":  ", 导师_英,
      )

      #if 副导师_英 != none {
        grid(
          columns: (auto, 1em, auto),
          align: (right, left, left),
          [Associate Supervisor], ":  ", 副导师_英,
        )
      }
    ]
    #v(25pt)
    #text(font: 字体.黑体)[*#日期.display("[month repr:long], [year]")*]
    #v(4pt)
  ]
