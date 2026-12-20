#import "../styles/fonts.typ": 字号

#let spine(字体, 论文题目_书脊, 作者名, family, size) = {
  set align(top + left)
  set text(size, font: 字体.at(family, default: family))
  [
    #set page(margin: (x: 1cm, y: 5.5cm))
    //#place(rect( width: 100%,height: 100%,)) //显示页边距
    #set text(size, font: 字体.at(family, default: family))
    #set align(top + left)

    #let r(c) = if (c.contains(regex("[[:ascii:]]"))) {
      c
    } else {
      rotate(-90deg, c)
    }

    #move(dx: 18.45cm, dy: -0.7em, rotate(90deg, origin: (left + bottom))[
      #set align(left)
      #stack(
        dir: ltr,
        ..论文题目_书脊
          .clusters()
          .map(
            c => r(c),
          ),
      )
    ])
    #set align(bottom + right)
    #move(dx: -0.5cm, dy: 0em, rotate(90deg, origin: (right + bottom))[
      #set align(left)
      #set text(size, font: 字体.at(family, default: family))
      #box(width: 5em, stack(
        dir: ltr,
        ..作者名
          .clusters()
          .map(
            c => r(c),
          )
          .intersperse(1fr),
      ))
    ])
  ]
}
