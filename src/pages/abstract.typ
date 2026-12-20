#let abstracts(字体, others, 关键词, 关键词_英) = {
  assert(关键词.len() <= 5 and 关键词.len() == 关键词_英.len(), message: "中英文关键词数量应一致，且不超过五个")
  heading(numbering: none, outlined: true, "摘　要")

  others.摘要

  set par(first-line-indent: 0em)
  v(1em)
  text(font: 字体.黑体)[关键词：]
  关键词.join("；")


  // English abstract

  heading(numbering: none, outlined: true, "Abstract")

  set par(first-line-indent: (amount: 2em, all: true), justify: true)


  others.摘要_英

  v(1em)
  set par(first-line-indent: 0em)
  [*Keywords:* ]
  关键词_英.join("; ")
}
