#let partcounter = counter("part")
#let chaptercounter = counter("chapter")
#let appendixcounter = counter("appendix")
#let footnotecounter = counter(footnote)
#let rawcounter = counter(figure.where(kind: "code"))
#let imagecounter = counter(figure.where(kind: image))
#let tablecounter = counter(figure.where(kind: table))
#let equationcounter = counter(math.equation)
#let appendix() = {
  appendixcounter.update(50)
  chaptercounter.update(0)
  counter(heading).update(0)
}
// 记录正文部分逻辑页码与物理页码奇偶是否一致
#let mainpageparity = state("main-parity", true)

#let chinesenumber(num, standalone: false) = if num < 11 {
  ("零", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十").at(num)
} else if num < 100 {
  if calc.rem(num, 10) == 0 {
    chinesenumber(calc.floor(num / 10)) + "十"
  } else if num < 20 and standalone {
    "十" + chinesenumber(calc.rem(num, 10))
  } else {
    chinesenumber(calc.floor(num / 10)) + "十" + chinesenumber(calc.rem(num, 10))
  }
} else if num < 1000 {
  let left = chinesenumber(calc.floor(num / 100)) + "百"
  if calc.rem(num, 100) == 0 {
    left
  } else if calc.rem(num, 100) < 10 {
    left + "零" + chinesenumber(calc.rem(num, 100))
  } else {
    left + chinesenumber(calc.rem(num, 100))
  }
} else {
  let left = chinesenumber(calc.floor(num / 1000)) + "千"
  if calc.rem(num, 1000) == 0 {
    left
  } else if calc.rem(num, 1000) < 10 {
    left + "零" + chinesenumber(calc.rem(num, 1000))
  } else if calc.rem(num, 1000) < 100 {
    left + "零" + chinesenumber(calc.rem(num, 1000))
  } else {
    left + chinesenumber(calc.rem(num, 1000))
  }
}

// 标题层级始终使用点号。浮动体与公式读取目标处的编号设置。
#let separators = state("thu-separators", (figure: ".", table: ".", equation: "."))
#let object-number(loc, kind, n, suffix: "") = {
  let chapter = chaptercounter.at(loc).first()
  let prefix = numbering(if appendixcounter.at(loc).first() == 50 { "A" } else { "1" }, chapter)
  let value = prefix + separators.at(loc).at(kind) + str(n) + suffix
  if kind == "equation" { "（" + value + "）" } else { value }
}

#let chinesenumbering(..nums, location: none, kind: none) = context {
  let loc = if location == none { here() } else { location }
  let app = appendixcounter.at(loc).first() == 50
  if kind != none {
    object-number(loc, kind, nums.pos().last())
  } else if nums.pos().len() == 1 {
    if app { "附录" + numbering("A", ..nums) } else { "第" + str(nums.pos().first()) + "章" }
  } else {
    numbering(if app { "A.1" } else { "1.1" }, ..nums)
  }
}

#let equation-suffix = state("thu-subeq", "")
#let equation-label-font = state("thu-equation-label-font", ("Times New Roman", "SimSun"))
// 保留编号左右两端的全角字宽，防止独立式号在版心右边缘被压缩。
#let display-tag(value) = box([#box()#value#box()])
#let equation-tag = state("thu-tag", none)
#let equation-number(eq) = {
  let loc = eq.location()
  if equation-tag.at(loc) != none { return "（" + equation-tag.at(loc) + "）" }
  let suffix = equation-suffix.at(loc)
  object-number(loc, "equation", equationcounter.at(loc).first(), suffix: suffix)
}

#let numbered-kinds = ("定理","引理","定义","推论","注","命题","假设","例","猜想","公理","algorithm")
#let statement-no(el) = {
  let loc = el.location()
  object-number(loc, "figure", counter(figure.where(kind: el.kind)).at(loc).first())
}

#let equation(body: none, numbered: true, tag: none, label: none) = {
  assert(numbered or (tag == none and label == none), message: "无编号公式不能指定标签或自定义编号")
  let content = if body.func() == math.equation { body.body } else { body }
  if not numbered {
    math.equation(block: true, numbering: none, content)
  } else if tag != none {
    equation-tag.update(tag)
    [#math.equation(block: true, numbering: _ => context text(font: equation-label-font.get(), display-tag("（" + str(tag) + "）")), content)#label]
    equationcounter.update(n => n - 1)
    equation-tag.update(none)
  } else {
    [#math.equation(block: true, content)#label]
  }
}

// 将式号作为不可拆的行内单元。空盒隔开盒边和全角括号，避免 Typst
// 将右括号的后半格当作行末空白裁掉，或在相邻标点间压缩。
#let equation-ref(loc, value, prefix: false) = {
  link(loc, box([#if prefix [式] else { box() }#value#box()]))
}

#let refs(..targets) = context {
  if "audit" in sys.inputs { [#metadata(targets.pos())<thu-range>] }
  let entries = targets.pos().map(key => {
    let matches = query(key)
    assert(matches.len() == 1, message: "refs 标签不存在或不唯一：" + str(key))
    let el = matches.first()
    let loc = el.location()
    let section = chaptercounter.at(loc).first()
    let no = 0
    let value = ""
    let kind = ""
    let suffix = ""
    if el.func() == math.equation {
      assert(el.numbering != none, message: "未编号公式不能作范围引用")
      kind = "式"
      no = equationcounter.at(loc).first()
      value = equation-number(el)
      if equation-tag.at(loc) != none { section = key }
      if equation-suffix.at(loc) != "" {
        section = (section, no)
        no = range(1, 27).find(n => numbering("a", n) == equation-suffix.at(loc))
      }
    } else if el.func() == heading {
      let nums = counter(heading).at(loc)
      kind = if el.level == 1 { "章" } else { "节" }
      no = nums.last()
      section = nums.slice(0, -1)
      value = numbering(if appendixcounter.at(loc).first() == 50 { "A.1" } else { "1.1" }, ..nums)
      if appendixcounter.at(loc).first() == 50 and el.level == 1 { kind = "附录" }
    } else if el.func() == figure and el.kind == "subfigure" {
      let parent = query(figure.where(kind: image).before(loc)).last().location()
      section = parent
      kind = "子图"
      value = object-number(parent, "figure", imagecounter.at(parent).first())
      suffix = (el.numbering)(1)
      no = range(1, 27).find(n => numbering("(a)", n) == suffix)
    } else if el.func() == figure {
      kind = if el.kind == image { "图" } else if el.kind == table { "表" } else if el.kind == "algorithm" { "算法" } else { el.kind }
      no = counter(figure.where(kind: el.kind)).at(loc).first()
      value = object-number(loc, if el.kind == table { "table" } else { "figure" }, no)
    } else { panic("refs 不支持该标签") }
    (kind: kind, section: section, n: no, value: value, suffix: suffix, loc: loc)
  })
  assert(entries.len() > 0 and entries.all(e => e.kind == entries.first().kind), message: "同组引用需同类")
  let kind = entries.first().kind
  let parts = ()
  let i = 0
  while i < entries.len() {
    let first = entries.at(i)
    let j = i
    while j + 1 < entries.len() and entries.at(j+1).section == first.section and entries.at(j+1).n == entries.at(j).n + 1 { j += 1 }
    let last = entries.at(j)
    let part = if kind == "式" { equation-ref(first.loc, first.value, prefix: i == 0) }
      else { link(first.loc, first.value + first.suffix) }
    if j > i {
      part += [～] + if kind == "式" { equation-ref(last.loc, last.value) }
        else { link(last.loc, if kind == "子图" { last.suffix } else { last.value }) }
    }
    parts.push(part)
    i = j + 1
  }
  let series = parts.join([、], last: [和])
  if kind in ("章","节") { [第#series#kind] }
  else if kind == "式" { series }
  else if kind == "子图" { [图~#series] } else { [#kind~#series] }
}
