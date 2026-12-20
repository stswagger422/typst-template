#let main = [
  = 绪论 <chap:intro>

  本文研究 *加粗*、_强调_、行内代码 `code` 与公式 $x_1^2 + frac(a,b)$，
  以及 $bb(R) + cal(F) + bold(Phi)$。
  引用文献 @AF2 和 @AF3，交叉引用 @fig:sample、@tab:sample、@eq:sample、@sec:method。

  == 方法 <sec:method>

  行间公式：

  $ E = m c^2 $ <eq:sample>

  多行公式：

  $ a &= b + c \\
  d &= e $

  列表：

  - 第一项
  - 第二项
    - 嵌套项

  + 编号一
  + 编号二

  #tupian(
    body: "../images/sample.png",
    width: 50%,
    caption: [示例图片],
    legend: [图注说明],
    label: <fig:sample>,
  )

  组合图 @fig:group 的最后一幅是 @fig:last 。

  #tupian(
    width: 80%, columns: 2, column-gutter: 8pt, row-gutter: 6pt,
    body: (
      (image: "../images/sample.png", caption: [甲], width: 75%),
      (image: "../images/sample.png", caption: [乙]),
      (image: "../images/sample.png", caption: [丙]),
      (image: "../images/sample.png", caption: [丁], label: <fig:last>),
    ),
    caption: [组合示例], label: <fig:group>,
  )

  #biaoge(
    caption: [示例表格],
    columns: (3cm, 1fr),
    width: 80%,
    column-gutter: 8pt,
    inset: (x: 4pt, y: 2pt),
    align: (left, right),
    body: [
      | *名称*         | *数值*     |
      | -------------- | ---------: |
      | Alpha#super[a] | 1#super[b] |
      | Beta           | 2          |
    ],
    note: (a: [注一说明。], b: [注二说明。]),
    label: <tab:sample>,
  )

  #biaoge(
    caption: [整体说明表格],
    columns: (40%, 60%),
    body: [
      | *甲* | *乙* |
      | ---- | ---- |
      | 1    | 2    |
    ],
    note: [数据为示例数据。],
    label: <tab:noted>,
  )

  #figure(
    image("../images/sample.png", width: 40%),
    caption: [原生图片],
  ) <fig:native>

  #figure(
    table(
      columns: 2,
      align: (left, right),
      table.header([*A*], [*B*]),
      [1], [2],
      [3], [4],
    ),
    caption: [原生表格],
  ) <tab:native>

  #algorithm(
    caption: [示例算法],
    label: <alg:sample>,
    input: [输入 $x$],
    output: [输出 $y$],
    steps: (
      [初始化 $y = 0$],
      (while: [$x > 0$], do: (
        [更新 $y = y + x$],
        [更新 $x = x - 1$],
      )),
      (return: [$y$]),
    ),
  )

  #theorem(title: [示例定理], label: <thm:sample>)[
    对任意 $x$，有 $x^2 >= 0$。
  ]

  #proof[证明略。]
]
