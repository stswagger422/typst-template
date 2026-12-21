#let template-version = read("src/VERSION").trim()
#import "src/pages/committee.typ": committee, authorization
// thu-thesis.typ - 清华大学学位论文 Typst 模板核心库
// --------------------------------------------------
// 本模板遵循《清华大学研究生学位论文写作指南 (202605)》
// 使用 Typst 0.15.1 验证
// --------------------------------------------------


#import "src/styles/fonts.typ": *
#import "src/components.typ": *
#import "src/pages/back.typ": closing-pages
#import "src/pages/spine.typ": spine

// #let lengthceil(len, unit: 字号.小四) = calc.ceil(len / unit) * unit
#import "src/numbering.typ": *
#import "src/writing.typ": writing-options, auto-notation, edit-summary, decimal-text, audit-data

#let chineseunderline(s, width: 300pt, bold: false) = context {
  let chars = s.clusters()
  let n = chars.len()
  let i = 0
  let now = ""
  let ret = ()

  while i < n {
    let c = chars.at(i)
    let nxt = now + c

    if measure(nxt).width > width or c == "\n" {
      if bold {
        ret.push(strong(now))
      } else {
        ret.push(now)
      }
      ret.push(v(-1em))
      ret.push(line(length: 100%))
      if c == "\n" {
        now = ""
      } else {
        now = c
      }
    } else {
      now = nxt
    }

    i = i + 1
  }

  if now.len() > 0 {
    if bold {
      ret.push(strong(now))
    } else {
      ret.push(now)
    }
    ret.push(v(-0.9em))
    ret.push(line(length: 100%))
  }

  ret.join()
}

#let chineseoutline(title: "目　　录", depth: none, indent: false) = {
  heading(title, numbering: none, outlined: false)
  context {
    let it = here()
    let elements = query(heading.where(outlined: true).after(it))

    for el in elements {
      // Skip list of images and list of tables
      if partcounter.at(el.location()).first() < 20 and el.numbering == none { continue }

      // Skip headings that are too deep
      if depth != none and el.level > depth { continue }

      let maybe_number = if el.numbering != none {
        if el.numbering == chinesenumbering {
          chinesenumbering(..counter(heading).at(el.location()), location: el.location())
        } else {
          numbering(el.numbering, ..counter(heading).at(el.location()))
        }
        h(0.5em)
      }

      let line = {
        if indent {
          h(1em * (el.level - 1))
        }

        if el.level == 1 {
          v(0.5em, weak: true)
        }

        if maybe_number != none {
          //style(styles => {
          //  let width = measure(maybe_number, styles).width
          box(
            width: auto, //lengthceil(width),
            link(el.location(), if el.level == 1 {
              strong(maybe_number)
            } else {
              maybe_number
            }),
          )
          //})
        }

        link(el.location(), if el.level == 1 {
          strong(el.body)
        } else {
          el.body
        })

        box(width: 1fr, h(10pt) + box(width: 1fr, repeat[.]) + h(10pt))

        // Page number
        let footer = query(selector(<__footer__>).after(el.location()))
        let page_number = if footer == () {
          0
        } else {
          counter(page).at(footer.first().location()).first()
        }

        link(el.location(), if el.level == 1 {
          strong(str(page_number))
        } else {
          str(page_number)
        })

        linebreak()
        v(-0.2em)
      }

      line
    }
  }
}

#import "src/pages/outline.typ": listoffigures, contents-pages

#let codeblock(raw, caption: none, outline: false) = {
  figure(
    if outline {
      rect(width: 100%)[
        #set align(left)
        #raw
      ]
    } else {
      set align(left)
      raw
    },
    caption: caption,
    kind: "code",
    supplement: "",
  )
}

#let booktab(columns: (), aligns: (), width: auto, caption: none, ..cells) = {
  let headers = cells.pos().slice(0, columns.len())
  let contents = cells.pos().slice(columns.len(), cells.pos().len())
  set align(center)

  if aligns == () {
    for i in range(0, columns.len()) {
      aligns.push(center)
    }
  }

  let content_aligns = ()
  for i in range(0, contents.len()) {
    content_aligns.push(aligns.at(calc.rem(i, aligns.len())))
  }

  /*return*/
  figure(
    block(
      width: width,
      grid(
        columns: auto,
        row-gutter: 1em,
        line(length: 100%),
        [
          #set align(center)
          #box(
            width: 100% - 1em,
            grid(
              columns: columns,
              ..headers
                .zip(aligns)
                .map(it => [
                  #set align(it.last())
                  #strong(it.first())
                ])
            ),
          )
        ],
        line(length: 100%),
        [
          #set align(center)
          #box(
            width: 100% - 1em,
            grid(
              columns: columns,
              row-gutter: 1em,
              ..contents
                .zip(content_aligns)
                .map(it => [
                  #set align(it.last())
                  #it.first()
                ])
            ),
          )
        ],
        line(length: 100%),
      ),
    ),
    caption: caption,
    kind: table,
  )
}

#import "src/styles/document.typ": *
#import "src/pages/cover.typ": *
#import "src/pages/abstract.typ": abstracts

#let chapter_conf(
  写作模式: "定稿", 缩略语展开: "全文",
  图编号分隔符: ".",
  表编号分隔符: ".",
  公式编号分隔符: ".",
  数学字体: auto, // 可填 "Cambria Math"、"Latin Modern Math" 或 "New Computer Modern Math"
  数学风格: "GB", // GB、ISO、TeX
  引用样式: "上标", // 上标、行内
  字体: Win字体,
  参考文献格式: "gb-7714-2015-numeric",
  doc: none,
  右页起章: false,
  显示章节目录: false,
  ..args,
) = {
  // 1. 页面与基础文字设置（对应《研究生学位论文写作指南（202605）》）
  // - 页边距：默认上/下/左/右 3cm（可在此处调整以满足学院特殊要求）。（见《写作指南》2.4.1（页面设置），页14）
  // - 段落：首行缩进为 2em（约两个中文字符），行距可通过 `leading` 调整以满足写作指南中对行距的规定（若需严格 20pt 行距，请在此处与 `text` 字号一并微调）。
  set page(
    margin: 3cm,
    numbering: "1",
  )

  show: apply_base_style.with(字体)

  // 右页起章控制：用于独立章节文件或嵌入整篇论文时，保证一级标题从右页开始
  let pagebreakToRight = () => {
    if 右页起章 {
      pagebreak(to: "odd", weak: true)
    } else {
      pagebreak(weak: true)
    }
  }

  // 2. 编号规则（章节/图表/公式编号均按章编号，符合写作指南）
  if 数学字体 != auto { 字体 = 字体 + (数学: 数学字体) }
  assert(数学风格 in ("GB", "ISO", "TeX"))
  assert(引用样式 in ("上标", "行内"))
  assert((图编号分隔符, 表编号分隔符, 公式编号分隔符).all(v => v in (".", "-")))
  separators.update((figure: 图编号分隔符, table: 表编号分隔符, equation: 公式编号分隔符))
  writing-options(写作模式, 缩略语展开)
  statement-font.update(字体.黑体)
  show: numbered-document.with(字体)
  show: math-style.with(数学风格, 引用样式, 参考文献格式)

  // 3. 标题样式（视作完整论文环境，启用按章重置计数与右页起章）
  show heading: it => heading_style_handler(it, 字体, is_full_thesis: true, pagebreakToRight: pagebreakToRight)

  // --- 正文内容 (Main Body) ---
  set align(left + top)
  set par(
    first-line-indent: (amount: 2em, all: true),
    justify: true,
    leading: 8pt, // 12pt字号 + 8pt行间距 = 20pt固定行距
    spacing: 8pt
  )
  set text(字号.小四, font: 字体.宋体)
  set page(
    margin: 3cm,
    numbering: "1",
  )
  // 记录正文起始处物理页与逻辑页(counter(page))的奇偶是否一致
  context {
    let phys = here().page()
    let logical = counter(page).at(here()).first()
    mainpageparity.update(calc.rem(phys, 2) == calc.rem(logical, 2))
  }

  // 章节目录（局部 show 规则避免一级标题触发分页，suppress 页码）
  if 显示章节目录 {
    set page(numbering: none)
    show heading.where(level: 1): it => {
      set align(center)
      set text(size: 字号.三号)
      v(24pt)
      it.body
      v(18pt)
    }
    outline(title: "目　录", indent: 1em)
  }
  counter(page).update(1)

  doc
}

#let conf(
  写作模式: "定稿", 缩略语展开: "全文",
  // --- 字体设置 (Fonts) ---
  字体: Win字体,
  // --- 论文基本信息 (Basic Info) ---
  学位层次: "博士",
  学位类型: "学术",
  学位名称: "工学博士",
  文章类型: auto,
  作者名: "某某某",
  作者_英: "Some Guy",
  论文题目: [清华大学研究生学位论文 Typst 模板],
  论文题目_书脊: "清华大学研究生学位论文 Typst 模板", // 仅用于书脊，不含换行
  论文题目_英: "Tsinghua Thesis Typst Template",
  副标题: auto,
  院系: "某某系",
  英文学位名: "Doctor of Philosophy",
  专业: "某某专业",
  专业_英: "Some Major",
  导师: "某某某 教授",
  导师_英: "Professor Some Prof",
  副导师: none,
  副导师_英: none,
  日期: datetime.today(),
  关键词: ("Typst", "模板"),
  关键词_英: ("Typst", "Template"),
  // --- 名单设置 (Lists) ---
  指导小组名单: (),
  公开评阅人名单: (),
  答辩委员会名单: (),
  // --- 格式设置 (Formatting) ---
  参考文献格式: "gb-7714-2015-numeric", // 推荐使用国标格式
  文献库: "ref.bib",
  目录深度: 3,
  输出模式: "自动", // 自动沿用双面打印，也可设为“打印”或“电子”
  书脊作者: auto,
  书脊字体: "仿宋",
  书脊字号: auto, // 学位默认值或长度，如 15pt
  图编号分隔符: ".",
  表编号分隔符: ".",
  公式编号分隔符: ".",
  数学字体: auto, // 可填 "Cambria Math"、"Latin Modern Math" 或 "New Computer Modern Math"
  数学风格: "GB", // GB、ISO、TeX
  引用样式: "上标", // 上标、行内
  公式清单: false,
  附录图表入清单: false,
  生成书脊: false,
  联合导师: none,
  联合导师_英: none,
  密级: "",
  保密年限: 0,
  双面打印: false,
  盲审版本: false,
  插图清单: true,
  附表清单: true,
  合并图表清单: false,
  符号表: true,
  代码清单: false,
  右页起章: false,
  // --- 内容注入 (Content Injection) ---
  others: none, // 包含摘要、致谢等前言后记内容
  doc: none, // 论文正文内容
) = {
  输出模式 = sys.inputs.at("output", default: 输出模式)
  assert(输出模式 in ("自动", "电子", "打印"))
  assert(not 盲审版本 or sys.inputs.at("mode", default: 写作模式) == "定稿", message: "盲审版请切换为定稿")
  if 输出模式 != "自动" { 双面打印 = 输出模式 == "打印" }
  assert(副导师 == none or 联合导师 == none, message: "副导师和联合导师只能填写一位")
  assert(密级 == "" or 保密年限 > 0, message: "请填写保密年限")
  let pagebreakToRight = () => context {
    if not 右页起章 {
      pagebreak(weak: true)
    } else {
      // 根据正文页码（counter(page)）与物理页码奇偶关系，
      // 选择合适的物理奇偶页作为“正文奇数页”。
      let same = mainpageparity.get()
      let target = if same { "odd" } else { "even" }
      [#metadata("before")<thu-recto-start>]
      pagebreak(to: target, weak: true)
      [#metadata("after")<thu-recto-end>]
    }
  }

  let blank-page() = {
    let p = here().page()
    if 双面打印 and query(<front-end>).first().location().page() < p and p < query(<body-start>).first().location().page() {
      return true
    }
    if not 右页起章 { return false }
    let markers = selector(<thu-recto-start>).or(<thu-recto-end>)
    let prior = query(markers.before(here())).at(-1, default: none)
    let next = query(markers.after(here())).at(0, default: none)
    (prior != none and next != none and prior.value == "before" and next.value == "after"
      and prior.location().page() < p and p < next.location().page())
  }
  set page(
    "a4",
    margin: 3cm,
    header: context {
      footnotecounter.update(0)
      let nextFooterLoc = query(selector(<__footer__>).after(here())).first().location()
      let chaptersBefore = query(selector(heading.where(level: 1)).before(nextFooterLoc))
      let currentChapNumber = chaptercounter.at(nextFooterLoc).first()
      if chaptersBefore != () and not blank-page() {
        move(dy: -0.35cm, [
          #set align(center)
          #set par(spacing: 0pt, first-line-indent: 0pt)
          #set text(字号.五号, font: 字体.宋体)
          #if currentChapNumber > 0 and chaptersBefore.last().numbering != none {
            chinesenumbering(currentChapNumber) + h(1em)
          }
          #chaptersBefore.last().body
          #v(-5pt)
          #move(dy: 9pt, line(length: 100%))
          #v(-18pt)
        ])
      }
    },

    footer: context [
      #set align(center)
      #set text(字号.五号, font: 字体.宋体)
      #if query(selector(heading).before(here())) != () and not blank-page() [
        #move(dy: 0cm, [
          #move(dy: -11.3pt, context counter(page).display())
        ])
      ]#label("__footer__")
    ],
  )

  set text(字号.一号, font: 字体.宋体, lang: "zh")
  set align(center + horizon)
  if 数学字体 != auto { 字体 = 字体 + (数学: 数学字体) }
  assert(数学风格 in ("GB", "ISO", "TeX"))
  assert(引用样式 in ("上标", "行内"))
  assert((图编号分隔符, 表编号分隔符, 公式编号分隔符).all(v => v in (".", "-")))
  separators.update((figure: 图编号分隔符, table: 表编号分隔符, equation: 公式编号分隔符))
  writing-options(写作模式, 缩略语展开)
  statement-font.update(字体.黑体)
  show: numbered-document.with(字体)
  show: math-style.with(数学风格, 引用样式, 参考文献格式)
  set list(indent: 2em)
  set enum(indent: 2em)

  show: apply_base_style.with(字体)

  // --- 标题样式设置 (Heading Styles) ---
  show heading: it => heading_style_handler(it, 字体, is_full_thesis: true, pagebreakToRight: pagebreakToRight)

  // --- 封面 (Cover) ---
  // 本段实现封面排版，严格参照《研究生学位论文写作指南（202605）》的封面与题名页要求。
  // 建议填写项（均在 `metadata.typ` 的 `settings` 中配置）：
  // - 论文题目（中/英）、论文题目用于书脊的单行表示、作者姓名、院系/单位、学科/专业、导师/副导师、提交日期、学位（中文/英文）等。
  // - 盲审时另行核对正文和附录中的身份信息。
  // 注：封面页边距及排版（题目字号、单位信息与日期位置）可在此处微调以满足学院的特殊规范。
  assert(学位层次 in ("博士", "硕士") and 学位类型 in ("学术", "专业"), message: "请检查学位层次和学位类型")
  if 文章类型 == auto { 文章类型 = if 学位层次 == "博士" { "Dissertation" } else { "Thesis" } }
  if 副标题 == auto { 副标题 = "申请清华大学" + 学位名称 + (if 学位类型 == "专业" { "专业" } else { "" }) + "学位论文" }
  if 盲审版本 {
    作者名 = "匿名"
    作者_英 = "Anonymous"
    导师 = "匿名"
    导师_英 = "Anonymous"
    副导师 = none
    副导师_英 = none
    联合导师 = none
    联合导师_英 = none
  }
  cover-zh(字体, 论文题目, 副标题, 院系, 学位类型, 学位名称, 专业, 作者名, 导师, 副导师, 日期, 联合导师, 密级, 保密年限)

  let next-front-page() = pagebreak(to: if 双面打印 { "odd" } else { none })
  if 生成书脊 and not 盲审版本 {
    next-front-page()
    let size = if 书脊字号 != auto { 书脊字号 } else if 学位层次 == "博士" { 16pt } else { 15pt }
    spine(字体, 论文题目_书脊, if 书脊作者 == auto { 作者名 } else { 书脊作者 }, 书脊字体, size)
  }
  set align(top + left)
  set text(字号.小四, font: 字体.宋体)
  //英文封面

  next-front-page()

  cover-en(字体, 论文题目_英, 文章类型, 学位类型, 学位名称, 英文学位名, 专业_英, 作者_英, 导师_英, 副导师_英, 日期, 联合导师_英)

  set page(margin: 3cm)

  if not 盲审版本 {
    next-front-page()
    committee(字体, 指导小组名单, 公开评阅人名单, 答辩委员会名单)

    next-front-page()
    authorization(字体, others.授权)
  }

  // 中文摘要

  if 双面打印 { pagebreak(to: "odd", weak: true) }
  set page(numbering: "I")
  counter(page).update(1)
  set par(leading: 8pt, spacing: 8pt, justify: true, first-line-indent: (amount: 2em, all: true))

  abstracts(字体, others, 关键词, 关键词_英)
  set par(first-line-indent: 0pt)
  contents-pages(字体, 目录深度, 插图清单, 附表清单, 合并图表清单, 代码清单, 公式清单, 附录图表入清单)
  if 符号表 {
    heading(numbering: none, outlined: true, "符号和缩略语说明")
    show terms.item: it => grid(columns: (8em, 1fr), it.term, it.description)
    others.符号和缩略语
    auto-notation()
  }

  [#metadata("front-end") <front-end>]
  pagebreak(to: if 双面打印 { "odd" } else { none })

  // --- 正文内容 (Main Body) ---

  set align(left + top)
  set par(
    first-line-indent: (amount: 2em, all: true),
    justify: true,
    leading: 8pt, // 12pt字号 + 8pt行间距 = 20pt固定行距 (符合指南要求)
  )
  set text(字号.小四, font: 字体.宋体)
  set page(
    margin: 3cm, // 标准页边距 (符合指南 2.4.1 要求)
    numbering: "1",
  )
  // 记录正文起始处物理页与逻辑页(counter(page))的奇偶是否一致
  context {
    let phys = here().page()
    let logical = counter(page).at(here()).first()
    mainpageparity.update(calc.rem(phys, 2) == calc.rem(logical, 2))
  }
  counter(page).update(1)
  [#metadata("body-start") <body-start>]

  doc

  // 附录

  if others.附录 != [] {
    appendix()
    others.附录
  }

  if not 盲审版本 {
    closing-pages(字体, others, confidential: 密级 != "")
  }
  edit-summary()
  if "audit" in sys.inputs { audit-data() }
}

#let tupian(
  body: none, width: auto, caption: [未命名图片], legend: none,
  label: none, settings: none, columns: 2, column-gutter: 12pt, row-gutter: 10pt,
) = {
  let grouped = type(body) == array
  let size = if width != auto { width } else if grouped { 100% } else { 70% }
  let visual = if grouped {
    assert(body.len() in range(1, 27), message: "每组需要 1 至 26 幅子图")
    let tracks = if type(columns) == array { columns } else {
      assert(type(columns) == int and columns > 0)
      (1fr,) * columns
    }
    block(width: size, grid(
      columns: tracks,
      column-gutter: column-gutter,
      row-gutter: row-gutter,
      align: center + bottom,
      ..body.enumerate().map(((i, panel)) => {
        let letter = numbering("(a)", i + 1)
        let target = panel.at("label", default: none)
        let panel-width = panel.at("width", default: 100%)
        let position = panel.at("align", default: center)
        grid.cell(colspan: panel.at("colspan", default: 1), rowspan: panel.at("rowspan", default: 1),
          align: position + horizon, [
          #figure(
            kind: "subfigure", supplement: [图], outlined: false,
            numbering: _ => letter,
            [
              #set align(position)
              #set par(first-line-indent: 0pt, spacing: 0pt, leading: 2pt)
              #image(panel.image, width: panel-width, height: panel.at("height", default: auto), fit: panel.at("fit", default: "contain"))
              #v(4pt)
              #text(11pt)[#letter #panel.caption]
            ],
          )#target
        ])
      }),
    ))
  } else {
    image(body, width: size)
  }
  align(center)[
    #block(breakable: false)[
      #figure(kind: image, visual, caption: caption)#label
      #if legend != none {
        v(-6pt)
        set align(left)
        set par(justify: true, first-line-indent: 0pt, leading: 2.1pt, spacing: 0pt)
        text(10.5pt)[#legend]
        v(12pt)
      }
    ]
  ]
}

#let landscape(body) = {
  set page(flipped: true, margin: 3cm)
  body
}

#let datatable(file: none, sheet: 0, precision: none, header-rows: 1, ..options) = {
  let rows = if lower(file).ends-with(".xlsx") {
    import "@preview/spreet:0.2.0"
    let book = spreet.decode(read(file, encoding: none))
    if type(sheet) == int { book.values().at(sheet) } else { book.at(sheet) }
  } else { csv(file) }
  let formatted = rows.enumerate().map(((i, row)) => row.map(v => {
    let cell = str(v)
    if i >= header-rows and precision != none and cell.contains(regex("^[+-]?[0-9]+(\\.[0-9]+)?([eE][+-]?[0-9]+)?$")) {
      cell = decimal-text(cell, precision)
    }
    if cell == "" or cell in ("<", "^") { box[#cell] } else { text(cell) }
  }))
  biaoge(body: formatted, header-rows: header-rows, ..options)
}
