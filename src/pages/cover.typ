#import "../numbering.typ": chinesenumber
#import "@preview/a2c-nums:0.0.1": int-to-cn-simple-num

// 202605 分项封面。基线以纸张上边缘为原点，独立于题目和导师行数。
#let scatterChars(value, width: none) = {
  let chars = value.trim().clusters()
  if width == none or chars.len() * 1em > width { value.trim() }
  else { box(width: width, chars.join(h(1fr))) }
}

#let supervisor(value) = {
  let parts = value.trim().split(regex("[，,\\s]+"))
  if parts.len() == 2 {
    scatterChars(parts.first(), width: 4em) + h(1em) + scatterChars(parts.last(), width: 3em)
  } else { value }
}

#let cover-zh(字体, 论文题目, 副标题, 院系, 学位类型, 学位名称, 专业, 作者名, 导师, 副导师, 日期, 联合导师, 密级, 保密年限) = {
  set page(margin: (y: 6cm, x: 4cm))
  set text(16pt, font: 字体.宋体, top-edge: 0.8em, bottom-edge: -0.2em)
  set par(first-line-indent: 0pt, spacing: 0pt, justify: false)
  set align(top + center)
  let professional = 学位类型 == "专业"
  let engineering = professional and 学位名称 == "工程博士"
  let compact = professional and (专业 == "" or engineering)
  let extra = 联合导师 != none or 副导师 != none
  let field = if engineering { "类别" } else if 学位名称 == "工程硕士" { "工程领域" } else if professional { "专业领域" } else { "学科" }
  if 密级 != "" {
    place(top + left, dx: -35pt, dy: 97pt - 12.8pt - 6cm, text(font: 字体.黑体)[#密级★#保密年限 年])
  }
  let title-y = if compact { 196.2pt } else { 203pt }
  let title = block(width: 100%, {
    set text(26pt, font: 字体.黑体)
    set par(leading: if compact { 14.9pt } else { 20.7pt })
    论文题目
  })
  place(top + center, dy: title-y - 6cm - 20.8pt, title)
  context layout(size => {
    let height = measure(title, width: size.width).height
    assert(height <= 73pt, message: "中文题目超过两行，请检查题长和断行")
    let gap = if compact { 23pt } else if height > 27pt { 21pt } else if professional { 16.5pt } else { 13.2pt }
    place(top + center, dy: title-y - 6cm + height + gap - 12.8pt,
      text(tracking: 1pt)[(#副标题)])
  })

  let fields = (
    ("培养单位", 院系),
    ..(if 专业 == "" { () } else { ((field, 专业),) }),
    (if professional { "申请人" } else { "研究生" }, scatterChars(作者名, width: 4em)),
    ("指导教师", supervisor(导师)),
    ..(if 联合导师 == none { () } else { (("联合指导教师", supervisor(联合导师)),) }),
    ..(if 副导师 == none { () } else { (("副指导教师", supervisor(副导师)),) }),
  )
  let first = if engineering { 469.4pt } else if compact {
    if extra { if 学位名称.ends-with("博士") { 491.3pt } else { 484.2pt } } else { 512.6pt }
  } else if professional { 461.7pt } else { 464pt }
  place(top + left, dx: if compact { 40pt } else { 58pt }, dy: first - 6cm - 12.8pt, {
    set text(font: 字体.仿宋)
    set align(left)
    grid(
      columns: (5em, 22pt, 1fr),
      row-gutter: if compact { 12.35pt } else { 15pt },
      ..fields.map(((name, data)) => {
        // 联合指导教师共六字，向左扩展一格并保持所有冒号对齐。
        let key = if name.clusters().len() > 5 { move(dx: -1em, box(width: 6em, name)) } else { scatterChars(name, width: 5em) }
        (key, [：], data)
      }).flatten(),
    )
  })
  let stamp = if engineering {
    if 专业 == "" { 615pt } else { 643.6pt }
  } else if professional {
    if extra and 学位名称.ends-with("博士") { 662.7pt } else { 656pt }
  } else if 副导师 != none { 658pt } else { 661.5pt }
  place(top + center, dy: stamp - 6cm - 12.8pt, {
    int-to-cn-simple-num(日期.year()) + "年" + chinesenumber(日期.month(), standalone: true) + "月"
  })
  // 固定位置的内容仍需占用一张独立纸页。
  box(height: 1pt)
}

#let cover-en(字体, 论文题目_英, 文章类型, 学位类型, 学位名称, 英文学位名, 专业_英, 作者_英, 导师_英, 副导师_英, 日期, 联合导师_英) = {
  set page(margin: (top: 5.5cm, bottom: 5cm, x: 3.6cm))
  set align(top + center)
  set text(16pt, font: 字体.宋体, top-edge: 0.8em, bottom-edge: -0.2em)
  set par(first-line-indent: 0pt, spacing: 0pt, leading: 4pt, justify: false)
  let professional = 学位类型 == "专业"
  let engineering = professional and 学位名称 == "工程博士"
  let doctoral-field = engineering and 专业_英 != ""
  let line-at(y, body, size: 16pt, limit: none) = {
    let content = text(size, body)
    place(top + center, dy: y - 5.5cm - size * 0.8, content)
    if limit != none {
      context layout(area => {
        assert(measure(content, width: area.width).height <= limit,
          message: "英文封面内容超出预留区域，请检查题名、学位、专业或姓名的断行")
      })
    }
  }
  let bold(value) = text(font: 字体.黑体, weight: "bold", value)
  line-at(179pt, block(width: 100%, {
    set par(leading: 11.1pt)
    bold(论文题目_英)
  }), size: 20pt, limit: if engineering { 95pt } else { 126pt })
  let start = if engineering { 284.2pt } else { 319.6pt }
  line-at(start, [#文章类型 submitted to])
  line-at(start + 27.6pt, [*Tsinghua University*])
  line-at(start + 55.2pt, [in partial fulfillment of the requirement])
  line-at(start + 82.8pt, if professional { [for the professional degree of] } else { [for the degree of] })
  line-at(start + 110.4pt, bold(英文学位名))
  if 专业_英 != "" {
    if professional and not doctoral-field {
      line-at(548pt, bold([(#专业_英)]))
    } else {
      line-at(if doctoral-field { 421pt } else { 460.5pt }, [in])
      line-at(if doctoral-field { 446pt } else { 491.8pt }, bold(专业_英))
    }
  }
  let by = if engineering { if doctoral-field { 512pt } else { 485pt } } else if professional { 489.3pt } else { 538.8pt }
  line-at(by, text(font: 字体.黑体)[by])
  line-at(by + 34pt, bold(作者_英))
  let label-width = if engineering { 159pt } else { 176pt }
  line-at(if engineering { if doctoral-field { 597.8pt } else { 570.4pt } } else if professional { 602.8pt } else { 604.5pt }, grid(
    columns: (label-width, 8pt, 1fr),
    align: (right, left, left),
    row-gutter: if professional { 12pt } else { 16.2pt },
    [#文章类型 Supervisor:], [], 导师_英,
    ..(if 联合导师_英 != none { ([Co-supervisor:], [], 联合导师_英) } else { () }),
    ..(if 副导师_英 != none { ([Associate Supervisor:], [], 副导师_英) } else { () }),
  ), size: 15pt)
  line-at(if engineering { if doctoral-field { 686.6pt } else { 659.3pt } } else if professional { 691.6pt } else { 680.7pt }, bold(日期.display("[month repr:long], [year]")))
  box(height: 1pt)
}
