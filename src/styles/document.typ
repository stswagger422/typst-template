#import "fonts.typ": *
#import "../numbering.typ": *

#let numbered-document(字体, doc) = {
  set heading(numbering: chinesenumbering)
  set figure(
    numbering: (..nums) => context {
      let loc = here()
      if appendixcounter.at(loc).first() < 10 {
        numbering("1.1", chaptercounter.at(loc).first(), ..nums)
      } else {
        numbering("A.1", chaptercounter.at(loc).first(), ..nums)
      }
    },
  )
  set math.equation(
    numbering: (..nums) => context {
      let loc = here()
      set text(font: 字体.宋体)
      if appendixcounter.at(loc).first() < 10 {
        numbering("(1.1)", chaptercounter.at(loc).first(), ..nums)
      } else {
        numbering("(A.1)", chaptercounter.at(loc).first(), ..nums)
      }
    },
  )
  doc
}

#let apply_base_style(字体, doc) = {
  set text(
    字号.小四,
    font: 字体.宋体,
    lang: "zh",
    top-edge: 0.8em,
    bottom-edge: -0.2em,
  )
  set par(
    first-line-indent: (amount: 2em, all: true),
    justify: true,
    leading: 8pt, // 12pt字号 + 8pt行间距 = 20pt固定行距 (符合指南要求)
    spacing: 8pt,
  )

  show math.equation: set text(font: 字体.at("数学", default: "Cambria Math"), size: 12pt)
  show math.equation.where(block: true): set block(above: 6pt, below: 6pt)
  show figure.caption: set figure.caption(separator: h(1em))

  // 脚注样式
  // 严格遵循《写作指南》第 9 页要求：
  // 1. 序号使用 ①...⑩
  // 2. 脚注处序号为正文（非上标），与内容空半个汉字符
  // 3. 小五号宋体，单倍行距，悬挂缩进 1.5 字符
  set footnote(numbering: "①")
  show footnote.entry: it => {
    set text(字号.小五, font: 字体.宋体)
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
  show bibliography: set par(
    leading: 5.5pt,
    spacing: 8.5pt,
    first-line-indent: 0pt,
  )

  show figure: it => [
    #set align(center)
    #if not it.has("kind") {
      it
    } else if it.kind == image {
      it.body
      [
        #set text(11pt)
        #v(6pt) // 图题段前 6pt
        #it.caption
        #v(12pt) // 图题段后 12pt
      ]
    } else if it.kind == table {
      set text(11pt)
      if it.caption != none {
        block(above: 12pt, below: 6pt, sticky: true, it.caption)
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
        // Handle equations
        link(el_loc, [
          式
          #chinesenumbering(
            chaptercounter.at(el_loc).first(),
            equationcounter.at(el_loc).first(),
            location: el_loc,
            brackets: true,
          )
        ])
      } else if el.func() == figure {
        // Handle figures
        if el.kind == image {
          link(el_loc, [
            图
            #chinesenumbering(chaptercounter.at(el_loc).first(), imagecounter.at(el_loc).first(), location: el_loc)
          ])
        } else if el.kind == table {
          link(el_loc, [
            表
            #chinesenumbering(chaptercounter.at(el_loc).first(), tablecounter.at(el_loc).first(), location: el_loc)
          ])
        } else if el.kind == "code" {
          link(el_loc, [
            代码
            #chinesenumbering(chaptercounter.at(el_loc).first(), rawcounter.at(el_loc).first(), location: el_loc)
          ])
        }
      } else if el.func() == heading {
        // Handle headings
        if el.level == 1 {
          link(el_loc, chinesenumbering(..counter(heading).at(el_loc), location: el_loc))
        } else {
          link(el_loc, [
            第
            #chinesenumbering(..counter(heading).at(el_loc), location: el_loc)
            节
          ])
        }
      }

      // Remove suffix spacing
      h(0em, weak: true)
    }
  }

  show emph: it => text(font: 字体.楷体, style: "italic", it.body)
  show raw: set text(font: 字体.代码)

  doc
}

#let heading_helper(it, size, above, below) = {
  set text(size, top-edge: 0.8em, bottom-edge: -0.2em)
  set par(leading: if it.level == 1 { 0.2em } else { 20pt - size }, spacing: 0pt)
  block(above: 0pt, below: 0pt, inset: (top: above, bottom: below), sticky: true, {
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
