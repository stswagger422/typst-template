# 研究生学位论文排版对照表

依据清华大学研究生院 2026 年 5 月版《研究生学位论文写作指南》。下表使用指南印刷页码。附录 A、B 的示例与文字规定有差异时按文字规定处理。院系或项目的专门要求由作者核对。

## 上游和本项目的分工

| 功能 | TnTT | 本项目采用的实现 | ThuThesis 7.7.1 |
|---|---|---|---|
| 配置 | define-config、degree、degree-type | 保留中文 settings，模板只接受硕博 | 映射 degree、degree-type 和学位名称 |
| 封面及名单 | cover、committee、spine | 独立页面，作者和导师在盲审时直接替换，按需插入书脊 | 使用文档类，入口将英文封面横向边距由 3.4 cm 修正为 3.6 cm |
| 前置材料 | abstract、list-of、notation | 摘要正文与配置分离，清单可合并，符号表可关闭 | abstract、listoffiguresandtables、denotation |
| 正文 | doc、main-matter | 按页重置脚注，保留本项目的三线表、算法、定理与源码解析接口 | 转换语义、标签和引用，字体和分页由文档类处理 |
| 文献 | bilingual-bibliography | 引入原组件，按条目处理英文 et al. 等缩写，仅列引用文献 | 同一文献库，默认 thuthesis-numeric |
| 后置材料 | acknowledge、declaration、achievement、review-of | 前后置材料单独维护，盲审略去实名页 | 使用内置声明和相应环境 |

TnTT 基准为 [84e7803](https://github.com/tuna/thuthesis-typst/tree/84e7803334e22bfc8bb5192392ebe148e6d9a7d8)。直接引入的文件为 [双语文献组件](src/pages/bilingual-bibliography.typ)，见 [MIT 许可](src/LICENSE-TnTT)。其余页面沿用本项目接口进行改写。LaTeX 快照位于 `tools/template/thuthesis-v7.7.1/`，不改动快照中的类文件。

## 格式与实现

| 指南 | 核对项目 | 实现位置 |
|---|---|---|
| §2.1–2.2，页 3–4 | 中英文封面、名单和授权页单面无篇眉页码。双面打印时为背面补空白页，中文摘要起双面，正文从右页开始 | `thu-thesis.typ` 的 conf、双面打印 |
| §2.3.1，页 4–6 | 中文封面上下 6 cm、左右 4 cm。题目 26 pt 黑体、1.25 倍行距，学位行和日期 16 pt 宋体，作者资料 16 pt 仿宋 | `src/pages/cover.typ` 的 cover-zh |
| §2.3.2，页 6 | 英文封面上 5.5 cm、下 5 cm、左右 3.6 cm。题名 20 pt Arial 粗体。学术博士 Doctor of Philosophy，学术硕士 Master of Arts 或 Master of Science | cover-en、`tools/typ2thu/emit_meta.py` |
| §2.3.3–4，页 6–7 | 无指导小组时省略相应标题；无公开评阅人时标明全隐名。硕博使用统一授权措辞 | `src/pages/committee.typ`、`matter/statements.typ` |
| §2.3.5，页 7 | 中英摘要各自起页，12 pt 正文，关键词对应、分号分隔、最多五个 | `matter/abstract.typ`、`src/pages/abstract.typ` |
| §2.3.6–8，页 7–8 | 目录默认三级，缩进 0、1、2 字，长标题悬挂。清单先图后表。目录、清单和符号说明 12 pt、20 pt 行距 | `src/pages/outline.typ`、conf |
| §2.3.9，页 8–9 | 章、节标题依次 16、14、13、12 pt，段前 24、24、12、12 pt，段后 18、6、6、6 pt。正文 12 pt、20 pt 基线距，首行缩进 2 字。脚注 9 pt、按页编号 | `src/styles/document.typ`、`src/styles/fonts.typ`、conf |
| §2.3.10 及第 3 章 | 文献 10.5 pt、16 pt 基线距、条目间另加 3 pt。数字标签与条目文字分栏 | `main.typ`、apply_base_style |
| §2.3.11–17，页 10–12 | 附录用 A、B 等编号，后接致谢、声明、简历和成果、评语、决议 | `src/numbering.typ`、`src/pages/back.typ`、`matter/` |
| §2.3.18–19，页 12–14 | 图表题 11 pt，图下表上。三线表 1.5、1、1.5 pt，表格文字 11 pt。公式按章编号，默认 Cambria Math 12 pt，上下各 6 pt | `src/components.typ`、`src/styles/document.typ` |
| §2.4，页 14–15 | A4，正文四边 3 cm，篇眉和页脚距边界约 2.2 cm。摘要起用大写罗马数字，正文起重新以阿拉伯数字编号 | conf、`tools/tests/test_layout.py` |

## 跨页表格

- 备注：`three_line_table` 实现了续表（自动在后续页首显示“续表”）与重复表头的行为，对应指南要求。`note` 参数实现表注，宽度等于表格宽度，置于表格底线之下，五号字，两种形态：字典 `(a: [..], b: [..])` 对应 tablenotes 的 `\item[a]` 条目（上标标签内缩 0.8 字符，正文与续行 1.5 字符起，threeparttable 默认版式）；内容 `[..]` 为整体说明（自动加“注：”前缀，缩进 2.5 字符）。带表注时，表格底部会多出一条与表注等高、每页重复的空白尾行，用来为表注预留位置，所以表格跨页时表注始终紧跟最后一行。

## 校验和使用边界

- 在项目根目录运行 `rtk proxy python -m pytest tools/tests -q`。安装 Typst、PyMuPDF、XeLaTeX 和 BibTeX 后可覆盖版面、转换与编译。版面测试使用随仓示例及 Windows 字体。
- 正文文字框高为 1 em。12 pt 字号另加 8 pt 得 20 pt 基线距。文献正文 10.5 pt 另加 5.5 pt，条目间再加 3 pt。标题、数学式和跨行表格需结合最终 PDF 检查。
- 摘要文件是简短示例。作者需检查中文题目不超过 25 字符、中文摘要 800–1000 字符且不超过一页、术语和单位、评阅名单、署名、评语及盲审正文。开源字体方案供缺少指定字体时预览。
- 两个引擎的分页、文献大小写和标点可能不同。手工编写的 Typst 样式规则不转换，支持范围见 [转换说明](tools/CONVERSION.md)。
