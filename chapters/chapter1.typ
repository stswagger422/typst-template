#import "_common.typ":*
#show: doc => chapter_conf(..settings, doc: doc)
#let main = [
  = 标题示例

  正文段落使用两端对齐和首行缩进。空行用于分段，行内公式如 $x=1$ 随正文排版。

  == 小节标题示例

  独立公式按章编号。式中 $x$ 表示待求变量。

  $ x = 1 $ <eq-example>

  在正文中引用 @eq-example 时，编号会随章节和公式位置自动更新。
]
#main
#bibliography("../" + settings.文献库, style: settings.参考文献格式)