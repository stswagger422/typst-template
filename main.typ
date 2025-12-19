// main.typ - 清华大学学位论文 Typst 模板入口文件
// --------------------------------------------------

#import "thu-thesis.typ": conf
#import "metadata.typ": settings, other_contents

// 应用模板配置
#show: doc => conf(
  ..settings, 
  doc: doc, 
  others: other_contents
)

// --- 正文开始 ---

// 包含各章节内容
#import "chapters/intro.typ": main as intro

#intro

// --- 参考文献 ---
#pagebreak()
#set text(lang: "en") // 参考文献通常使用英文标点规范
#bibliography(
  "ref.bib",
  title: "参考文献", 
  style: settings.参考文献格式 
)
#set text(lang: "zh")
