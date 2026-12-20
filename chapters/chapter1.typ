#import "_common.typ":*
#show: doc => chapter_conf(..settings, doc: doc)
#let main = [
  = 标题示例

  正文段落使用两端对齐和首行缩进。空行用于分段，行内公式如 $x=1$ 随正文排版。

  == 小节标题示例

  独立公式按章编号。式中 $x$ 表示待求变量。

  $ x = 1 $ <eq-example>

  在正文中引用 @eq-example 时，编号会随章节和公式位置自动更新。
  == 多行公式与子公式

  长公式可在运算符后换行，用 `&` 对齐等号。

  $ f(x) &= (x + 1)^2 + \
         &quad (x - 1)^2 \
         &= 2 x^2 + 2 $ <expanded>

  两个分量分别见 @component-x 和 @component-y 。

  #subequations((
    (body: $x = r cos theta$, label: <component-x>),
    (body: $y = r sin theta$, label: <component-y>),
  ))

  == 组合图与子图引用

  @fig-response 展示双频信号。@fig-time 给出时域波形，@fig-spectrum 给出对应的单边幅值谱。

  #tupian(
    columns: 2,
    column-gutter: 12pt,
    row-gutter: 10pt,
    body: (
      (image: "images/waveform.png", caption: [时域波形], label: <fig-time>),
      (image: "images/spectrum.png", caption: [单边幅值谱], label: <fig-spectrum>),
    ),
    caption: [双频信号的时域与频域表示],
    legend: [信号由频率为 5 Hz 和 12 Hz 的两个正弦分量叠加而成。],
    label: <fig-response>,
  )
]
#main
#bilingual-bibliography(read("../" + settings.文献库, encoding: none), full: false, style: settings.参考文献格式)