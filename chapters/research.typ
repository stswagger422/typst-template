#import "_common.typ": *
#show: body => chapter_conf(..settings, doc: body)

#let main = [
  = 工科论文写作示例 <ch-research>

  == 方程和符号 <sec-model>

  用单自由度模型说明#abbr("AMB")的线性化响应。设转子质量为 #symbol("mass")，等效刚度为 #symbol("stiffness")，激励角频率为 #symbol("speed")。下文中的 #abbr("AMB") 采用相同的线性化参数。

  $ symbol("mass")ddot(x) + c dot(x) + symbol("stiffness")x = F(t) $ <dyn-motion>
  $ F(t) = F_0 cos(omega t) $ <dyn-force>

  式中，$c$ 为等效阻尼系数，$F_0$ 为激励幅值。#refs(<dyn-motion>, <dyn-force>) 给出了受迫振动模型。代入参数时，单位可写为 #qty(3000, "r/min")、#qty(25, "°C") 和 #qty(3.2e-5, "m")。

  // 不编号与自定义编号均不占用自动序号。
  #equation(body: $x(0) = 0$, numbered: false)
  #equation(body: $dot(x)(0) = 0$, tag: "IC", label: <initial-speed>)

  == 推导与算法 <sec-method>

  #proposition(title: [无阻尼自由振动], label: <prop-frequency>)[
    当 $m > 0$、$k > 0$ 且阻尼和外力均为零时，系统的固有角频率为 $sqrt(k/m)$。
  ]
  #proof[将 $x = A cos(omega t)$ 代入无阻尼齐次方程，对非零振幅有 $k - m omega^2 = 0$。]

  根据 @prop-frequency 和 @initial-speed ，可构造自由振动试算。@alg-frequency 给出频率的计算步骤。

  #algorithm(
    caption: [由质量与刚度计算固有角频率],
    label: <alg-frequency>,
    input: [正质量 $m$ 与正刚度 $k$],
    output: [固有角频率],
    steps: ([计算 $s = k/m$], [返回 $sqrt(s)$]),
  )

  == 表格与数据

  #refs(<test-parameters>, <test-results>) 分别演示多级表头和数据文件导入。各数值仅作排版示例。

  #biaoge(
    caption: [不同工况的参数对照],
    label: <test-parameters>,
    columns: (1fr, 1fr, 1fr, 1fr, 1fr),
    header-rows: 2,
    header-lines: ((1, 2, 3), (1, 4, 5)),
    body: [
      | 工况 | 输入参数 | < | 输出参数 | < |
      | --- | --- | --- | --- | --- |
      | ^ | 质量 (kg) | 刚度 (N/m) | 振幅 (mm) | 耗时 (s) |
      | A | 1.2 | 1200 | 0.125 | 1.3 |
      | B | 1.4 | 1500 | 0.320 | 2.2 |
    ],
  )

  #datatable(
    file: "data/results.csv", caption: [转速扫描示例], label: <test-results>,
    columns: (1fr, 1fr, 1fr), precision: 3, long: true,
    note: [数据由外部 CSV 文件提供。],
  )
]
#main
