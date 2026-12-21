// 可独立编译。在 main.typ 中导入 main 即可加入整篇论文。
#import "_common.typ": *
#show: body => chapter_conf(..settings, doc: body)
#let main = [
  = 数据和图形示例 <ch-workbench>

  本章与前文使用同一份符号库。#abbr("AMB") 的频域结果可以用 #abbr("FFT") 计算。

  #theorem(title: [实对称矩阵的特征值], label: <thm-real>)[实对称矩阵的特征值均为实数。]
  #theorem(title: [正交对角化], label: <thm-orthogonal>)[实对称矩阵可正交对角化。]

  #refs(<thm-real>, <thm-orthogonal>) 可用于分析无阻尼系统。下式列出几种常用数学记号。

  #equation(body: $ matbold(M) vecbold(x), quad trans(M), quad inv(M), quad norm(x), quad diag(a,b) $, numbered: false)
  #equation(body: $ diff(t), quad deriv(x,t), quad pderiv(x,t), quad real(z), quad imag(z) $, numbered: false)

  @fig-panel 中，#refs(<panel-a>, <panel-b>, <panel-c>) 演示左侧跨行的布局，@panel-d 跨两列。

  #tupian(
    columns: (2fr, 1fr),
    body: (
      (image: "images/waveform.png", caption: [时域], rowspan: 2, label: <panel-a>),
      (image: "images/spectrum.png", caption: [频域], label: <panel-b>),
      (image: "images/spectrum.png", caption: [频域对照], label: <panel-c>),
      (image: "images/waveform.png", caption: [时域对照], colspan: 2, height: 3cm, fit: "contain", align: center, label: <panel-d>),
    ),
    caption: [不规则组合图排版示例], label: <fig-panel>,
  )

  @tab-workbook 来自工作簿，@tab-scan 演示横向分页。

  #datatable(file: "data/example.xlsx", sheet: 0, precision: 2, caption: [工作簿数据], label: <tab-workbook>)

  #landscape[
    #datatable(
      file: "data/results.csv", caption: [横向扫描数据], label: <tab-scan>,
      columns: (1fr, 1fr, 2fr), width: 80%, long: true,
      precision: 3, note: [每次编译读取当前文件。],
    )
  ]

  恢复纵向。#todo[复核实验参数] #added[补充说明。] #deleted[待删除的旧稿。] #replaced[旧结论][新结论]。
]
#main
