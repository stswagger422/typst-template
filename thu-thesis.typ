#import "src/pages/committee.typ": committee
// thu-thesis.typ - 清华大学学位论文 Typst 模板核心库
// --------------------------------------------------
// 本模板遵循《清华大学研究生学位论文写作指南 (202605)》
// 使用 Typst 0.15.1 验证
// --------------------------------------------------

#import "@preview/cuti:0.3.0": show-cn-fakebold
#show: show-cn-fakebold

#import "src/styles/fonts.typ": *
#import "src/components.typ": *
#import "src/pages/back.typ": closing-pages
#import "src/pages/spine.typ": spine

// #let lengthceil(len, unit: 字号.小四) = calc.ceil(len / unit) * unit
#import "src/numbering.typ": *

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
  show: numbered-document.with(字体)

  // 3. 标题样式（视作完整论文环境，启用按章重置计数与右页起章）
  show heading: it => heading_style_handler(it, 字体, is_full_thesis: true, pagebreakToRight: pagebreakToRight)

  // --- 正文内容 (Main Body) ---
  set align(left + top)
  set par(
    first-line-indent: (amount: 2em, all: true),
    justify: true,
    leading: 8pt, // 12pt字号 + 8pt行间距 = 20pt固定行距
    spacing: 10pt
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
  生成书脊: false,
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
  let pagebreakToRight = () => context {
    if not 右页起章 {
      pagebreak(weak: true)
    } else {
      // 根据正文页码（counter(page)）与物理页码奇偶关系，
      // 选择合适的物理奇偶页作为“正文奇数页”。
      let same = mainpageparity.get()
      let target = if same { "odd" } else { "even" }
      skippedstate.update(true)
      pagebreak(to: target, weak: true)
      skippedstate.update(false)
    }
  }

  let blank-before-body() = {
    let p = here().page()
    双面打印 and query(<front-end>).first().location().page() < p and p < query(<body-start>).first().location().page()
  }
  set page(
    "a4",
    margin: 3cm,
    header: context {
      footnotecounter.update(0)
      let nextFooterLoc = query(selector(<__footer__>).after(here())).first().location()
      let chaptersBefore = query(selector(heading.where(level: 1)).before(nextFooterLoc))
      let currentChapNumber = chaptercounter.at(nextFooterLoc).first()
      if chaptersBefore != () and not blank-before-body() {
        move(dy: -0.35cm, [
          #set align(center)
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
      #if query(selector(heading).before(here())) != () and not blank-before-body() [
        #move(dy: 0cm, [
          #move(dy: -11.3pt, context counter(page).display())
        ])
      ]#label("__footer__")
    ],
  )

  set text(字号.一号, font: 字体.宋体, lang: "zh")
  set align(center + horizon)
  show: numbered-document.with(字体)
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
  }
  cover-zh(字体, 论文题目, 副标题, 院系, 学位类型, 专业, 作者名, 导师, 副导师, 日期)

  let next-front-page() = pagebreak(to: if 双面打印 { "odd" } else { none })
  if 生成书脊 and not 盲审版本 {
    next-front-page()
    spine(字体, 论文题目_书脊, 作者名)
  }
  set align(top + left)
  set text(字号.小四, font: 字体.宋体)
  //英文封面

  next-front-page()

  cover-en(字体, 论文题目_英, 文章类型, 学位类型, 英文学位名, 专业_英, 作者_英, 导师_英, 副导师_英, 日期)

  set page(margin: 3cm)

  if not 盲审版本 {
    next-front-page()
    committee(字体, 指导小组名单, 公开评阅人名单, 答辩委员会名单)

    // 关于学位论文使用授权的说明
    set par(justify: true)
    next-front-page()
    [
      #set align(left + top)
      //#show heading: set text(字号.二号, font: 字体.黑体)
      //#heading(numbering: none, outlined: false, [关于学位论文使用授权的说明])
      #[
        #set align(center)
        #v(39pt)
        #text(字号.二号, font: 字体.黑体)[关于学位论文使用授权的说明]
        #v(25pt)
      ]

      #set text(字号.四号)
      #set par(justify: true, leading: 1em, spacing: 14pt)

      #others.授权

      #v(23pt)
      #set text(字号.小四)
      #h(32pt) 作者签名：\_\_\_\_\_\_\_\_\_\_\_\_　　　　导师签名：\_\_\_\_\_\_\_\_\_\_\_\_
      #v(16pt)
      #h(32pt) 日　　期：\_\_\_\_\_\_\_\_\_\_\_\_　　　　日　　期：\_\_\_\_\_\_\_\_\_\_\_\_
    ]
    }

  // 中文摘要

  if 双面打印 { pagebreak(to: "odd", weak: true) }
  set page(numbering: "I")
  counter(page).update(1)
  set par(leading: 8pt, spacing: 0pt, justify: true, first-line-indent: (amount: 2em, all: true))

  abstracts(字体, others, 关键词, 关键词_英)
  set par(first-line-indent: 0pt)
  contents-pages(字体, 目录深度, 插图清单, 附表清单, 合并图表清单, 代码清单)
  if 符号表 and others.符号和缩略语 != [] {
    heading(numbering: none, outlined: true, "符号和缩略语说明")
    show terms.item: it => grid(columns: (8em, 1fr), inset: (y: 4pt), it.term, it.description)
    others.符号和缩略语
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
    closing-pages(字体, others)
  }
}

#let tupian(body: none, width: 70%, caption: [未命名图片], legend: none, label: none, settings: none) = {
  align(center)[
    #block(breakable: false)[
      #figure(
        image(body, width: width),
        caption: caption,
      ) #label
      #if legend != none {
        v(-12pt)
        set align(left)
        set par(justify: true)
        text(10.5pt)[#legend]
        v(12pt)
      }
    ]
  ]
}

// --- 算法与定理辅助函数 ---
// 调用形式是 Typst → LaTeX 转换器的契约，详见 CONVERSION.md。
// 说明：Typst 侧只做基本排版，正式编号与格式以 thuthesis LaTeX 输出为准。
