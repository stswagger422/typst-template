# 清华大学 Typst 学位论文模板 使用说明

## 1. 项目结构
本模板基于 `uo-Tsinghua-Thesis-Typst-Template` 进行了模块化改进，并参照 202605 版《研究生学位论文写作指南》。主要文件/目录：

- `main.typ`: 主入口文件，负责组织章节和参考文献。
- `thu-thesis.typ`: 模板核心逻辑，包含样式、字体与辅助函数（如 `tupian`、`biaoge`）。
- `metadata.typ`: 仅保留 `settings` 用户配置。
- `chapters/`: 存放各章节正文。
- `intro`: 正文示例。
- `_common`: 导入章节的公共模块，方便各个章节单独预览。
- `ref.bib`: 参考文献库。
- `MAPPING`: 指南$\rightarrow$模板，映射说明文件。
- `image/`: 图片保存路径。

## 2. 快速开始
1. 配置信息与摘要：打开 `metadata.typ`，在 `settings` 中填入论文题目、作者等信息，在 `matter/abstract.typ` 中编写中英文摘要，在 `matter/acknowledgements.typ` 中编写致谢。
2. 编写正文：在 `chapters/` 目录下创建 `.typ` 文件。导入公共模块`_common.typ`以及配置`#show: doc => chapter_conf(..settings, doc: doc)`后。
3. 在章节文件中以 `#let main = [ ... ]` 定义该章内容。
4. 使用`#main`和`#bilingual-bibliography(read("../" + settings.文献库, encoding: none), full: false, style: settings.参考文献格式)`产生正文和参考文献。
5. 在 `main.typ` 中导入并调用。

示例：在章节文件（`chapters/intro.typ`）中：

```typst
#import "_common.typ":*
#show: doc => chapter_conf(..settings, doc: doc)
#let main = [
  = 章节标题
  正文内容...
]
#main
#bilingual-bibliography(read("../" + settings.文献库, encoding: none), full: false, style: settings.参考文献格式)
```

在 `main.typ` 中导入并调用：

```typst
#import "chapters/intro.typ": main as intro

#intro
```

采用此模式可以把章节内容作为值导出，便于在 `main.typ` 中按需重排或组合章节。

## 3. 核心功能与规范
- 202605 指南适配：默认页边距（上/下/左/右均为 3.0cm）和固定 20pt 行间距。
- 字体切换：在 `metadata.typ` 中可一键切换 Windows 字体（宋体/黑体）或开源字体。
- 图表自动编号：按章编号（如 图 1.1），自动处理中文标签。
- 三线表支持：使用 `#biaoge()` 便捷生成符合规范的三线表，支持跨页自动生成“续表”题。
- 图片插入：使用 `#tupian()` 插入图片，支持图注并避免图题跨页。
- 公式编号：公式按章编号（如 式（1.1））。

- `输出模式` 可选“自动”“电子”“打印”，两种引擎共用。附录图表默认不入清单。
- 借助 `#subequations` 排子公式，`#apprefs` 排附录独立文献，`#inlinecite` 和 `#supercite` 可指定引用样式。完整语法见 [使用手册](MANUAL.md)。
- 运行 `rtk proxy python tools/check_format.py main.pdf` 可抽查编译结果。

## 4. 维护与更新
- 样式修改：在 `thu-thesis.typ` 中调整 `set` 和 `show` 规则。
- 内容修改：大多数用户仅需更改 `metadata.typ`、`matter/` 与 `chapters/` 中的内容。

## 5. 转换为 thuthesis LaTeX

转换工具、配置、生成物和文档都在 `tools/` 目录，入口见 `tools/README.md`。

注意：交叉引用直接写 `@fig:xxx`、`@tab:xxx`，不要在前面重复写“图/表”；
转换器会像 Typst 模板一样自动补中文前缀。