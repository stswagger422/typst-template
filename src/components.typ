#import "numbering.typ": chinesenumbering, equation-suffix, equationcounter, appendixcounter, chaptercounter
#import "styles/fonts.typ": *

// tablem包: 允许使用类markdown语法绘制表格
#import "@preview/tablem:0.2.0": tablem

#let _render-table(caption, body, note, tracks, alignment, target, gap, padding) = {
  let explicit-width = target != auto
  if gap == auto {
    gap = if tracks == auto and not explicit-width { 1.5em } else { 0pt }
  }

  let render = tablem.with(
    render: (caption, columns: auto, headline, ..cells) => {
      let widths = if tracks == auto {
        if explicit-width { (1fr,) * columns } else { (auto,) * columns }
      } else { tracks }
      assert(type(widths) == array and widths.len() == columns, message: "columns 需与表格列数一致")
      let aligns = if type(alignment) == array { alignment } else { (alignment,) * columns }
      assert(aligns.len() == columns, message: "align 需与表格列数一致")
      assert(aligns.all(a => a in (left, center, right)), message: "align 仅支持 left、center、right")
      set text(11pt)
      block(width: target, breakable: true, above: 0pt, below: 0pt, layout(area => {
        // 百分比按扣除列间距后的宽度计算，避免总和为 100% 时表格溢出。
        assert(type(gap) == length and gap.to-absolute() >= 0pt, message: "column-gutter 应为非负长度")
        let available = area.width - gap.to-absolute() * (columns - 1)
        assert(available > 0pt, message: "列间距超过表格宽度")
        let sizes = widths.map(w => if type(w) == ratio { w * available } else { w })
        assert(sizes.all(w => w == auto or (type(w) == length and w.to-absolute() > 0pt)
          or (type(w) == fraction and w > 0fr)), message: "columns 请使用 auto、正长度、百分比或正 fr 值")
        let fixed = sizes.filter(w => type(w) == length).sum(default: 0pt).to-absolute()
        assert(fixed <= available + 0.01pt, message: "固定列宽与列间距之和超过表格宽度")
        [
          #set par(leading: 0.2em, spacing: 0pt, first-line-indent: 0pt)
          #let firstHeader = state("fh", true)//标记是否是第一个表头的状态
          // 表格本体。tail 为追加在底线之后的内容（仅带表注时使用）。
          // at/first 只在量取表格宽度时由外层传入：被 measure 的表格是以匿名位置排版的，
          // 在那种位置上查不到本文的图表编号与 state，必须改用外层捕获的真实位置。
          #let make-table(at: none, first: none, ..tail) = table(
            columns: sizes,
            column-gutter: gap,
            inset: padding,
            stroke: none,
            align: (x, y) => aligns.at(x) + horizon,
            table.hline(y: 1, stroke: 1.5pt),
            table.hline(y: 2, stroke: 1pt),
            table.header(
              // 自动“续表”的实现方式
              table.cell(colspan: columns, inset: 0pt, align: center + horizon, [
                #set text(11pt)
                #v(12pt) // 表题段前 12pt
                #context {
                  let is-first = if first == none { firstHeader.get() } else { first }
                  let at-real = if at == none { here() } else { at }
                  if is-first {
                    [表]
                    if first == none {
                      firstHeader.update(false)
                    }
                  } else {
                    [续表]
                  }
                  let loc = query(selector(figure.where(kind: table)).before(at-real)).last().location()
                  chinesenumbering(
                    counter("chapter").at(loc).first(),
                    counter(figure.where(kind: table)).at(loc).first(),
                    location: loc, kind: "table",
                  ) //手动生成表的编号
                }
                #h(1em)
                #caption //表题本体
                #v(6pt) // 表题段后 6pt
              ]),
              ..headline.children, //表头
            ),
            ..cells, //表格的其余部分
            table.hline(stroke: 1.5pt),
            ..tail,
          )
          #if note == none {
            make-table()
          } else {
            // 表注：宽度取表格的实际宽度，与表格左缘对齐（对应 LaTeX 侧 threeparttable 的 tablenotes）。
            // 做法是先量出表格宽度和表注高度，再给表格加一条与表注等高、每页重复的空白尾行：
            // 排版引擎会在每一页为这条尾行预留空间，所以表格跨页时表注始终紧跟最后一行，不会单独落到下一页。
            // 表注排在表格之后，再用负间距上移，填入尾行预留的空白。
            context layout(size => {
              let gap = 6pt // 表注首行与表格底线的间距
              let width = measure(make-table(at: here(), first: true), width: size.width).width
              let items = if type(note) == dictionary { note.pairs() } else { () }
              // 注意：block 的 inset 在外层 code 上下文求值，彼时字号仍是正文的 12pt，
              // 所以这里用字号常量显式计算，不能用 em（那会得到 12pt 基准的 1.5em=18pt）
              let nem = 字号.五号
              let note-block = block(
                width: width,
                inset: (left: if items.len() > 0 { 1.5 * nem } else { 0pt }),
                above: 0pt,
                below: 0pt,
                breakable: false,
              )[
                #set align(left)
                // 行框取固定比例（而非默认的“大写字母高度到基线”，那会让纯中文行的行距只有约 9pt），
                // 行距恒为 1.3 倍字号（13.65pt），与 LaTeX 侧五号字一致，不会因某行是否含西文而忽疏忽密。
                // bottom-edge 的长度以基线为原点，向下为负。
                #set text(字号.五号, top-edge: 0.88em, bottom-edge: -0.22em)
                #set par(leading: 0.2em, spacing: 0pt, first-line-indent: 0pt, justify: true)
                #if items.len() > 0 {
                  // 字典形态：对应 threeparttable 默认的 tablenotes 版式——标签位于左缘内缩 0.8em 处，
                  // 正文与续行都从 1.5em 起。标签装进 0.7em 宽的盒子里，避免上标撑高首行行框；
                  // 条与条之间的 spacing 补上段落之间缺失的行距，使所有行保持同一 13.65pt 基线网格。
                  for (mark, txt) in items {
                    par(spacing: 0.2em)[#h(-0.7em)#box(width: 0.7em)[#move(dy: -0.3em, text(0.7em, mark))]#txt]
                  }
                } else {
                  // 内容形态：整体说明，自动加“注：”前缀，正文与续行缩进 2.5em
                  par(hanging-indent: 2.5em)[注：#h(0.5em)#note]
                }
              ]
              let height = measure(note-block).height
              [
                #make-table(
                  table.footer(
                    table.cell(colspan: columns, inset: 0pt, block(height: height + gap)),
                  ),
                )
                #v(-height, weak: false)
                #note-block
                #v(12pt)
              ]
            })
          }
          #firstHeader.update(true)
        ]
      }))
    },
  )
  render(caption, body)
}

// 可以自动显示续表题的三线表（见《写作指南》2.3.19（图、表和表达式），页12-13）
// note: 表注，与表格等宽、左缘对齐，排在表格底线之下，五号字；表格跨页时，表注始终
// 紧跟表格最后一行，不会单独落到下一页。接受两种形态：
//   字典 (a: [..], b: [..]) → 每条附注独立成条，上标 a/b 作标签，对应 threeparttable
//                            默认的 tablenotes 版式（标签内缩 0.8em，正文与续行 1.5em 起）；
//   内容 [..]              → 整体说明，自动加“注：”前缀，正文与续行缩进 2.5em。
#let three_line_table(
  caption, body, note: none, settings: none,
  columns: auto, align: center, width: auto, column-gutter: auto, inset: (x: 1em, y: 3pt),
) = {
  // tablem 的 columns 是解析出的实际列数，跨列标题和页尾必须使用这个整数。
  _render-table(caption, body, note, columns, align, width, column-gutter, inset)
}

// biaoge: 可以生成带有标签和表题的三线表（见《写作指南》2.3.19（图、表和表达式），页12-13）
// note: 表注。字典形态 (a: [..], b: [..]) 与单元格内 #super[a] 等上标标记一一对应，
//       每条独立成条；内容形态 [..] 为整体说明，自动加“注：”前缀。
// kind: table 必须显式写出：带表注时表格被 context/layout 包裹，figure 无法自动识别出表格类型
#let _center-table = align.with(center)
#let biaoge(
  caption: [未命名表格], body: [], note: none, label: none, settings: none,
  columns: auto, align: center, width: auto, column-gutter: auto, inset: (x: 1em, y: 3pt),
) = {
  _center-table[
    // 续表标题在表头中绘制，保留 figure 供清单和交叉引用查询。
    #show figure.where(kind: table): set block(breakable: true)
    #show figure.where(kind: table): it => it.body
    #figure(
      kind: table,
      caption: caption,
      three_line_table(
        caption, body, note: note, settings: settings, columns: columns, align: align,
        width: width, column-gutter: column-gutter, inset: inset,
      ),
    ) #label
  ]
}

#let _algorithm_steps(steps, depth) = {
  set par(first-line-indent: 0pt, spacing: 2pt)
  for step in steps {
    if type(step) == content {
      block(inset: (left: 1.6em * depth), step)
    } else if type(step) == dictionary {
      let pad = 1.6em * depth
      if "while" in step {
        block(inset: (left: pad), [*while* #step.while])
        _algorithm_steps(if "do" in step { step.do } else { () }, depth + 1)
        block(inset: (left: pad), [*end while*])
      } else if "if" in step {
        block(inset: (left: pad), [*if* #step.if])
        _algorithm_steps(if "then" in step { step.then } else { () }, depth + 1)
        if "else" in step {
          block(inset: (left: pad), [*else*])
          _algorithm_steps(step.else, depth + 1)
        }
        block(inset: (left: pad), [*end if*])
      } else if "for" in step {
        block(inset: (left: pad), [*for* #step.for])
        _algorithm_steps(if "do" in step { step.do } else { () }, depth + 1)
        block(inset: (left: pad), [*end for*])
      } else if "return" in step {
        block(inset: (left: pad), [*return* #step.return])
      } else if "comment" in step {
        block(inset: (left: pad), text(fill: luma(100))[#step.comment])
      }
    }
  }
}

#let algorithm(caption: none, label: none, input: none, output: none, steps: ()) = {
  set align(left)
  block(
    width: 100%,
    stroke: 0.5pt + luma(150),
    inset: 10pt,
    radius: 3pt,
    breakable: true,
    [
      #if caption != none [
        #set align(center)
        #strong[算法：#caption]
        #v(6pt)
      ]
      #if input != none [#strong[输入：] #input \ ]
      #if output != none [#strong[输出：] #output \ ]
      #v(4pt)
      #_algorithm_steps(steps, 0)
    ],
  )
}

#let _theorem_block(kind, title, body) = block(
  above: 12pt,
  below: 6pt,
  [ #strong(kind)#if title != none [#strong[（#title）]]　#body ],
)

#let theorem(title: none, label: none, body) = _theorem_block("定理", title, body)
#let lemma(title: none, label: none, body) = _theorem_block("引理", title, body)
#let definition(title: none, label: none, body) = _theorem_block("定义", title, body)
#let corollary(title: none, label: none, body) = _theorem_block("推论", title, body)
#let remark(title: none, label: none, body) = _theorem_block("注", title, body)
#let proposition(title: none, label: none, body) = _theorem_block("命题", title, body)
#let assumption(title: none, label: none, body) = _theorem_block("假设", title, body)
#let example(title: none, label: none, body) = _theorem_block("例", title, body)
#let conjecture(title: none, label: none, body) = _theorem_block("猜想", title, body)
#let axiom(title: none, label: none, body) = _theorem_block("公理", title, body)
#let proof(body) = block(above: 6pt, below: 6pt, [ #strong[证明.]　#body #h(1fr) $square$ ])

// 使用同一个主编号，每行独立定位；组后下一条公式正常递增。
#let subequations(rows) = {
  assert(rows.len() in range(1, 27), message: "子公式组包含 1–26 行")
  for (i, row) in rows.enumerate() {
    if i > 0 { equationcounter.update(n => n - 1) }
    equation-suffix.update(numbering("a", i + 1))
    let target = row.at("label", default: none)
    [#math.equation(block: true, row.body.body)#target]
  }
  equation-suffix.update("")
}

// 每个附录单独列出文献。条目按传入次序编号，引用无需占用正文文献序号。
#let apprefs(entries) = context {
  assert(appendixcounter.get().first() == 50, message: "apprefs 仅用于附录")
  let chapter = chaptercounter.get().first()
  heading(level: 2, numbering: none, outlined: false, [参考文献])
  set text(10.5pt)
  set par(leading: 5.5pt, first-line-indent: 0pt, spacing: 0pt)
  for (i, entry) in entries.enumerate() {
    let mark = numbering("[A.1]", chapter, i + 1)
    let target = entry.label
    [
      #figure(
        kind: "appref", supplement: [文献], outlined: false, numbering: _ => mark,
        block(above: 8.5pt, below: 0pt, breakable: false, align(left,
          grid(columns: (1cm, 1fr), mark, entry.body),
        )),
      )#target
    ]
  }
}

#let inlinecite(key, supplement: none) = {
  show cite: set super(typographic: false, size: 1em, baseline: 0pt)
  cite(key, supplement: supplement)
}

#let supercite(key, supplement: none) = {
  show cite: set super(typographic: false, size: 0.7em, baseline: -0.45em)
  cite(key, supplement: supplement)
}
