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
#let skippedstate = state("skipped", false)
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
#let equation-number(eq) = {
  let loc = eq.location()
  let suffix = equation-suffix.at(loc)
  object-number(loc, "equation", equationcounter.at(loc).first(), suffix: suffix)
}
