#import "_common.typ":*
#show: doc => chapter_conf(settings, doc: doc)
#let main = [
  = 第一章 标题示例

  正文内容...

  == 小节标题示例


  
  
]
#main
#bibliography("../ref.bib", style: settings.参考文献格式)