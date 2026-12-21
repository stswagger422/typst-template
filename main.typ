// main.typ - 清华大学学位论文 Typst 模板入口文件
// --------------------------------------------------

#import "thu-thesis.typ": conf
#import "metadata.typ": settings
#import "matter/abstract.typ": 摘要, 摘要_英
#import "matter/notation.typ": 符号和缩略语
#import "matter/appendix.typ": 附录
#import "matter/acknowledgements.typ": 致谢
#import "matter/resume.typ": 简历和成果
#import "matter/reviews.typ": 指导教师评语, 指导小组评语, 联合指导教师评语, 评审小组评语, 答辩委员会决议书
#import "matter/statements.typ": 授权, 声明, 涉密声明

#let other_contents = (
  授权: 授权,
  摘要: 摘要,
  摘要_英: 摘要_英,
  符号和缩略语: 符号和缩略语,
  附录: 附录,
  致谢: 致谢,
  声明: 声明,
  涉密声明: 涉密声明,
  简历和成果: 简历和成果,
  指导教师评语: 指导教师评语,
  指导小组评语: 指导小组评语,
  联合指导教师评语: 联合指导教师评语,
  评审小组评语: 评审小组评语,
  答辩委员会决议书: 答辩委员会决议书,
)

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

#import "chapters/chapter1.typ": main as chapter1
#chapter1
#import "chapters/research.typ": main as research
#research

// 仅列出正文引用的文献。英文条目的作者缩写由 TnTT 处理。
#import "src/pages/bilingual-bibliography.typ": bilingual-bibliography
#bilingual-bibliography(
  read(settings.文献库, encoding: none),
  title: "参考文献",
  full: false,
  style: settings.参考文献格式,
)
