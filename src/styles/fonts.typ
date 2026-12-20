// --- 字体定义 (Font Definitions) ---
#let Win字体 = (
  数学: "Cambria Math",
  宋体: ("Times New Roman", "SimSun"),
  黑体: ("Arial", "SimHei"),
  楷体: ("Times New Roman", "KaiTi"),
  仿宋: ("Times New Roman", "FangSong"),
  代码: ("Consolas", "Courier New"),
)

#let 开源字体 = (
  数学: "New Computer Modern Math",
  宋体: ("Tex Gyre Termes", "FandolSong"),
  黑体: ("Tex Gyre Heros", "FandolHei"),
  楷体: ("Tex Gyre Termes", "FandolKai"),
  仿宋: ("Tex Gyre Termes", "FandolFang"),
  代码: ("Consolas", "Courier New"),
)

#let 字号 = (
  初号: 42pt,
  小初: 36pt,
  一号: 26pt,
  小一: 24pt,
  二号: 22pt,
  小二: 18pt,
  三号: 16pt,
  小三: 15pt,
  四号: 14pt,
  中四: 13pt,
  小四: 12pt,
  五号: 10.5pt,
  小五: 9pt,
  六号: 7.5pt,
  小六: 6.5pt,
  七号: 5.5pt,
  小七: 5pt,
)

// 自定义中文字体组合，保留正文字体所需的西文字族。
#let 思源字体 = Win字体 + (
  宋体: ("Times New Roman", "Noto Serif SC"),
  黑体: ("Arial", "Noto Sans SC"),
)
#let 预览字体 = 思源字体 + (
  数学: "New Computer Modern Math",
  宋体: ("Libertinus Serif", "Noto Serif SC"),
  楷体: ("Libertinus Serif", "Noto Serif SC"),
  仿宋: ("Libertinus Serif", "Noto Serif SC"),
  代码: "DejaVu Sans Mono",
)
