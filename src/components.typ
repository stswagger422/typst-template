#import "numbering.typ": *
#import "styles/fonts.typ": *

// tablem包: 允许使用类markdown语法绘制表格
#import "@preview/tablem:0.2.0" as tm

#let _render-table(caption, body, note, tracks, alignment, target, gap, padding, headers, rules) = {
  let explicit-width = target != auto
  if gap == auto {
    gap = if tracks == auto and not explicit-width { 1.5em } else { 0pt }
  }

  let render(caption, columns: auto, headline, ..cells) = {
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
          // 17 号表格样张中 11 pt 字的单倍行框为 15.6 pt，单元格上下另留 3 pt。
          #set text(top-edge: 11.1pt, bottom-edge: -4.5pt)
          #set par(leading: 0pt, spacing: 0pt, first-line-indent: 0pt)
          #let firstHeader = state("fh", true)//标记是否是第一个表头的状态
          // 表格本体。tail 为追加在底线之后的内容（仅带表注时使用）。
          // at/first 只在量取表格宽度时由外层传入：被 measure 的表格是以匿名位置排版的，
          // 在那种位置上查不到本文的图表编号与 state，必须改用外层捕获的真实位置。
          // 表头分组线按 booktabs 的 cmidrule(lr) 在两端各收进 6 pt。
          // 在实际单元格内绘制，跨列宽度由表格引擎决定，续表沿用同一条规则。
          #for (row, first, last) in rules {
            assert(1 <= row and row < headers and 1 <= first and first <= last and last <= columns)
          }
          #show table.cell: cell => {
            let row = cell.y + cell.rowspan - 1
            let left-col = cell.x + 1
            let right-col = cell.x + cell.colspan
            for (after, first, last) in rules {
              if row == after and first <= left-col and right-col <= last {
                let trim-left = if left-col == first { 6pt } else { -gap / 2 }
                let trim-right = if right-col == last { 6pt } else { -gap / 2 }
                place(bottom + left, dx: trim-left,
                  line(length: 100% - trim-left - trim-right, stroke: 0.36pt))
              }
            }
            cell
          }
          #let partial(row) = if rules.any(r => r.first() == row) { 0.18pt } else { 0pt }
          #let pad = if type(padding) == dictionary { padding } else { (x: padding, y: padding) }
          #let inset-at(x, y) = {
            // Typst 的横线以行边界为中心，给相邻文字各补半个线宽。
            let before = if y == 1 { 0.75pt } else if y == headers + 1 { 0.5pt } else { partial(y - 1) }
            let after = if y == headers { 0.5pt } else { partial(y) }
            let vertical = pad.at("y", default: 0pt)
            pad + (top: vertical + before, bottom: vertical + after)
          }
          #let make-table(at: none, first: none, ..tail) = table(
            columns: sizes,
            column-gutter: gap,
            inset: inset-at,
            stroke: none,
            align: (x, y) => aligns.at(x) + horizon,
            table.hline(y: 1, stroke: 1.5pt),
            table.hline(y: headers + 1, stroke: 1pt),
            table.header(
              // 自动“续表”的实现方式
              table.cell(colspan: columns, inset: 0pt, align: center + horizon, [
                #set text(11pt, top-edge: 0.8em, bottom-edge: -0.2em)
                #set par(leading: 2.2pt)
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
                }#h(1em)#caption //表题本体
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
  }
  if type(body) != array and headers == 1 {
    return tm.tablem(caption, body, render: render)
  }
  let rows = body
  if type(body) != array {
    // tablem 0.2.0 默认把首行单独合并。多级表头需要先将表头行分在同一组。
    let tokens = tm._tablem-compose(tm._tablem-tokenize(body))
    let count = tokens.position(t => t == [ ])
    rows = tm._to-2d-array(tokens.filter(t => t != [ ]), count)
    let separator = rows.position(row => row.all(cell =>
      cell.has("text") and cell.text.contains(regex("^:?[-–—]+:?$"))))
    let _ = rows.remove(if separator == none { 1 } else { separator })
  }
  assert(headers >= 1 and headers <= rows.len(), message: "请检查表头行数")
  let n = rows.first().len()
  assert(n > 0 and rows.all(r => r.len() == n), message: "表格行的列数必须一致")
  let merged(rs) = if rs.len() == 0 { () } else { tm._process-merged-cells(rs) }
  render(caption, columns: n, table.header(..merged(rows.slice(0, headers))),
    ..merged(rows.slice(headers)))

}

// 可以自动显示续表题的三线表（见《写作指南》2.3.19（图、表和表达式），页12-13）
// note: 表注，与表格等宽、左缘对齐，排在表格底线之下，五号字；表格跨页时，表注始终
// 紧跟表格最后一行，不会单独落到下一页。接受两种形态：
//   字典 (a: [..], b: [..]) → 每条附注独立成条，上标 a/b 作标签，对应 threeparttable
//                            默认的 tablenotes 版式（标签内缩 0.8em，正文与续行 1.5em 起）；
//   内容 [..]              → 整体说明，自动加“注：”前缀，正文与续行缩进 2.5em。
#let three_line_table(
  caption, body, note: none, settings: none,
  header-rows: 1, header-lines: (), long: false,
  columns: auto, align: center, width: auto, column-gutter: auto, inset: (x: 1em, y: 3pt),
) = {
  // tablem 的 columns 是解析出的实际列数，跨列标题和页尾必须使用这个整数。
  _render-table(caption, body, note, columns, align, width, column-gutter, inset, header-rows, header-lines)
}

// biaoge: 可以生成带有标签和表题的三线表（见《写作指南》2.3.19（图、表和表达式），页12-13）
// note: 表注。字典形态 (a: [..], b: [..]) 与单元格内 #super[a] 等上标标记一一对应，
//       每条独立成条；内容形态 [..] 为整体说明，自动加“注：”前缀。
// kind: table 必须显式写出：带表注时表格被 context/layout 包裹，figure 无法自动识别出表格类型
#let _center-table = align.with(center)
#let biaoge(
  caption: [未命名表格], body: [], note: none, label: none, settings: none,
  header-rows: 1, header-lines: (), long: false,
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
        header-rows: header-rows, header-lines: header-lines, long: long,
      ),
    ) #label
  ]
}

#import "@preview/algorithmic:1.0.7" as algo

// 保持原有 steps 数据接口，行号和控制流缩进由 algorithmic 排版。
#let _algorithm_steps(steps) = {
  let lines = ()
  for step in steps {
    if type(step) == content {
      lines += algo.Line(step)
    } else if "while" in step {
      lines += algo.While(step.while, .._algorithm_steps(step.at("do", default: ())), kw3: "end while")
    } else if "for" in step {
      lines += algo.For(step.for, .._algorithm_steps(step.at("do", default: ())), kw3: "end for")
    } else if "if" in step {
      let yes = _algorithm_steps(step.at("then", default: ()))
      if "else" in step {
        lines += algo.If(step.if, ..yes, kw3: "")
        lines += algo.Else(.._algorithm_steps(step.else), kw3: "end if")
      } else {
        lines += algo.If(step.if, ..yes, kw3: "end if")
      }
    } else if "return" in step {
      lines += algo.Return(step.return)
    } else if "comment" in step {
      lines += algo.Comment(step.comment)
    }
  }
  lines
}

#let _statement(kind, target, body) = {
  show figure.where(kind: kind): set block(breakable: true)
  [#figure(kind: kind, supplement: kind, outlined: false, body)#target]
}

#let algorithm(caption: none, label: none, input: none, output: none, steps: ()) = {
  set align(left)
  set text(12pt)
  set par(first-line-indent: 0pt, spacing: 8pt, leading: 8pt, justify: false)
  show: algo.style-algorithm.with(
    caption-style: body => body,
    hlines: (grid.hline(stroke: 0.8pt), grid.hline(stroke: 0.4pt), grid.hline(stroke: 0.4pt)),
  )
  let key = strong
  show figure.caption: it => context {
    let num = object-number(here(), "figure", counter(figure.where(kind: "algorithm")).get().first())
    key([算法 #num]) + h(0.5em) + it.body
  }
  [#figure(
    kind: "algorithm", supplement: [算法], outlined: false,
    numbering: n => context object-number(here(), "figure", n),
    caption: if caption == none { [] } else { caption },
    block(width: 100%, {
      set par(spacing: 0pt)
      if input != none { block(inset: (y: 4pt))[#key[输入：]#input] }
      if output != none { block(inset: (y: 4pt))[#key[输出：]#output] }
      if steps.len() > 0 {
        algo.algorithm(
          inset: (x: 0pt, y: 4pt), indent: 0.75em,
          line-numbers-format: n => align(right)[#n: #h(0.4em)],
          .._algorithm_steps(steps),
        )
      }
    }),
  )#label]
}

#let statement-font = state("thu-statement-font", Win字体.黑体)
#let _theorem_block(kind, title, body, target) = _statement(kind, target, [
  #set align(left)
  #set par(first-line-indent: 0pt)
  #block(above: 6pt, below: 0pt)[
    #context text(font: statement-font.get())[#kind #object-number(here(), "figure", counter(figure.where(kind: kind)).get().first())#if title != none [ (#title)]：]#body
  ]
])

#let theorem(title: none, label: none, body) = _theorem_block("定理", title, body, label)
#let lemma(title: none, label: none, body) = _theorem_block("引理", title, body, label)
#let definition(title: none, label: none, body) = _theorem_block("定义", title, body, label)
#let corollary(title: none, label: none, body) = _theorem_block("推论", title, body, label)
#let remark(title: none, label: none, body) = _theorem_block("注", title, body, label)
#let proposition(title: none, label: none, body) = _theorem_block("命题", title, body, label)
#let assumption(title: none, label: none, body) = _theorem_block("假设", title, body, label)
#let example(title: none, label: none, body) = _theorem_block("例", title, body, label)
#let conjecture(title: none, label: none, body) = _theorem_block("猜想", title, body, label)
#let axiom(title: none, label: none, body) = _theorem_block("公理", title, body, label)
#let proof(body) = block(above: 8pt, below: 8pt, [
  #set par(first-line-indent: 0pt)
  #context text(font: statement-font.get())[证明] #body#h(1fr)#box(width: 0.55em, height: 0.55em, fill: black)
])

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
