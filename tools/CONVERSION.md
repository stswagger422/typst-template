# Typst → thuthesis LaTeX 转换器

这个工具把 `typst模板/` 里的论文源码转换成 `tools/latex-thesis/` 下的 LaTeX，
并用 thuthesis 模板编译验证。Typst 是唯一源文件；LaTeX 每次全量重新生成，
不要手工修改生成物。所有转换相关文件（配置、报告、生成物、文档）都放在 `tools/` 内。

## 快速开始

```bash
# 转换 + 编译 + 报告
python tools/convert.py

# 只生成，不编译
python tools/convert.py --no-compile

# 有警告也返回非零（适合放进脚本/CI）
python tools/convert.py --strict

# 只检查 thuthesis 模板兼容性，不写任何文件
python tools/convert.py --check-template

# 只编译 Typst 源文件，确认源码本身有效
python tools/convert.py --check-typst
```

配置在 `tools/convert.toml`，模板映射在 `tools/thuthesis_profile.toml`。

## 输出

生成物全部写在 `tools/latex-thesis/`，不会改动 Typst 模板目录中的其他文件：

```
tools/latex-thesis/
  main-typst.tex              # 主文件
  thusetup-typst.tex          # \input{thusetup} 后覆盖论文元信息
  data/generated/
    abstract.tex  committee.tex  denotation.tex
    chap01.tex chap02.tex ...  appendix.tex
    acknowledgements.tex resume.tex comments.tex resolution.tex
  figures/generated/...       # 从 Typst 图片目录复制
  ref/refs-typst.bib          # ref.bib 的 BibTeX 兼容副本
  thusetup.tex                # 首次从模板源复制，之后由你维护
  .typst2thu-template.json    # 模板同步清单（源路径/版本/更新文件）
```

`tools/latex-thesis/` 首次运行会自动从 `template_source` 初始化；`.gitignore`
只保留 `thusetup.tex`，其余生成物不入库。

转换报告写在 `tools/conversion-report.md`，包含：

- 转换错误/警告（带 `文件:行号`）
- 编译结果与 LaTeX 错误/未定义引用
- 模板兼容性检查
- 文献字段兼容处理记录
- 章节、图、表、公式、引用统计

## 模板同步与更新

`tools/convert.toml` 里配置模板源和输出目录（相对路径以该文件所在目录为基准）：

```toml
[paths]
typst_root = ".."                 # Typst 论文根目录
thuthesis_root = "latex-thesis"   # → tools/latex-thesis/
template_source = "template/thuthesis-v7.7.1"
profile = "thuthesis_profile.toml"
```

模板快照随仓库提供（`tools/template/`，LPPL 1.3c），不依赖本机下载路径。

每次运行 `convert.py` 时：

- 检查 `template_source` 中的 `thuthesis.cls` 版本；
- 把类文件、`.bst`/`.bbx`/`.cbx`、封面 logo PDF 同步到 `tools/latex-thesis/`；
- 版本变化时报告 `旧版本 → 新版本` 和更新文件列表；
- `thusetup.tex` 只在首次初始化时复制，之后**不会覆盖**；如果模板源的
  `thusetup.tex` 有变化，会提示你手动比较宏包/宏定义；
- `--no-sync` 可以跳过同步；
- `--check-template` 只读检查：扫描模板源的命令/环境兼容性，并显示
  `tools/latex-thesis/` 与源的同步状态（缺失/过期/已同步）。

同步清单写在 `tools/latex-thesis/.typst2thu-template.json`，记录源路径、版本和时间。

## 支持的 Typst 写法

| Typst | LaTeX（thuthesis） |
|---|---|
| `= 标题 <lab>` | `\chapter{...}\label{...}` |
| `==` / `===` / `====` | `\section` / `\subsection` / `\subsubsection` |
| `*加粗*` / `_强调_` / `` `代码` `` | `\textbf` / `\emph` / `\texttt` |
| 行内 `$...$` | `$...$` |
| 行间 `$ ... $`，label 写在 `$` 之后 | `equation` + `\label` |
| 多行 `&` / `\` | `aligned` |
| `cases(...)` / `mat(...)` / `vec(...)` | `cases` / `pmatrix` 等 |
| `- 项` / `+ 项`（可嵌套） | `itemize` / `enumerate` |
| `/ 术语: 说明` | `description`（在符号表中转成 `denotation`） |
| `#footnote[...]` | `\footnote{...}` |
| `#super[...]` / `#sub[...]` | `\textsuperscript` / `\textsubscript` |
| `#link("url")[...]` | `\href{url}{...}` |
| `@fig:x` / `@tab:x` / `@eq:x` / `@sec:x` | 自动补前缀：`图~\ref`、`表~\ref`、`式~\eqref`、`第~\ref~节` |
| `@bibkey` | `\cite{bibkey}`；连续的 `@a @b` 合并为 `\cite{a,b}` |
| `#tupian(...)` / `#figure(image(...))` | `figure` + `\includegraphics` |
| `#biaoge(...)` / `#figure(table(...))` | `table` + `booktabs` 三线表；`#biaoge` 的 `note:` 参数转 `threeparttable`/`tablenotes`，版式与 Typst 侧相同：字典 `(a: [..], ..)` 转默认 `\item[a]` 条目（上标标签内缩 0.8em，正文与续行 1.5em 起），内容 `[..]` 转“注：”整体说明（标签顶格，注文缩进 2.5em）；宽度均等于表格宽度 |
| 代码块 ```` ``` ```` | `verbatim` |
| `#algorithm(...)` | `algorithm` + `algorithmic` |
| `#theorem[...]` 等 | thuthesis 已定义的定理环境 |

正文中的 HTTP 和 HTTPS 网址会转为可点击的 LaTeX 链接。网址以中文句号等标点或空白结束；链接文字需要单独指定时可用 Typst 的 `#link`。普通图片和表格在源文出现处排版，当前页面空间不足时整体移到下一页。表格需要拆页时使用 `long: true`。

### 三线表列宽

`#biaoge` 与 `#three_line_table` 支持 `columns`、`align`、`width`、`column-gutter` 和 `inset`。示例见[使用手册](../MANUAL.md#64-表格)。转换时请使用字面量，长度单位支持 pt、em、mm、cm 和 in。整体宽度也支持百分比。列宽另支持 auto、百分比和 fr。内边距可用单个长度或 `(x: 4pt, y: 3pt)`。

- 固定列和百分比列使用 array 的 m 列，按列宽扣除左右内边距。百分比基准为整表宽度减去所有列间距。
- 含 fr 或只给了整体宽度时自动使用 tabularx。按比例分配的 X 列会补偿内边距，表注沿用 threeparttable。自动列的实际宽度随两端字体和断行而变化。
- 以上参数用于模板三线表。原生 `#figure(table(...))` 仍按原有方式转换。普通表默认是浮动表。`long: true` 使用 longtable，含 fr 时使用 xltabular。`header-rows`、`header-lines` 分别对应重复表头和 cmidrule。

### 组合图

`#tupian(body: ((image: "images/waveform.png", caption: [时域], label: <wave>), (image: "images/spectrum.png", caption: [频域], label: <freq>)), columns: 2, caption: [信号], label: <signal>)` 转换为一个 figure 下的多个 subfigure。ThuThesis 7.7.1 已加载 subcaption。总图和子图均可使用 `@` 引用，插图清单只列总图。

外层 width 是组合图宽度，内层 width 是图片占列宽的比例。支持 columns、column-gutter、row-gutter 和总图 legend。列数用正整数，或用列宽数组（如 `(2fr, 1fr)`）配合 colspan、rowspan、height、fit、align 生成非规则布局。宽度可用百分数，间距建议用 pt 或 mm。路径和分图题请直接写在数组内，不使用循环或变量动态生成。完整示例见 [chapter1.typ](../chapters/chapter1.typ)。

### 交叉引用的写法

Typst 模板的 `show ref` 会自动加“图/表/式/第x节”前缀，转换器保持一致。
因此正文里不要重复写前缀：

```typst
如 @fig:structure 所示。   // 正确，输出“如图 2.1 所示”
如图 @fig:structure 所示。 // 错误，输出“如图 图2.1 所示”
```

### 算法

Typst 使用 `@preview/algorithmic:1.0.7`，保留 `#algorithm` 入口。`while`、`if`、`else`、`for`、`return` 是 Typst 关键字，作为字典键时请加双引号。

```typst
#algorithm(
  caption: [算法名称],
  label: <alg:name>,
  input: [输入 $x$],
  output: [输出 $y$],
  steps: (
    [初始化 $y = 0$],
    ("while": [$x > 0$], do: (
      [更新 $y = y + x$],
      [更新 $x = x - 1$],
    )),
    ("if": [$y > 10$], then: ([记录警告],), "else": ([继续],)),
    ("return": [$y$]),
  ),
)
```

支持的步骤类型：普通内容（`\STATE`）、`while`、`if/then/else`、`for/do`、
`return`、`comment`。LaTeX 侧映射到 thusetup 已加载的 `algorithm` + `algorithmic`。

### 定理

```typst
#theorem(title: [名称], label: <thm:name>)[
  定理正文。
]

#proof[证明正文。]
```

可用：`theorem`、`lemma`、`definition`、`corollary`、`remark`、`proposition`、
`assumption`、`example`、`conjecture`、`axiom`、`proof`。
thuthesis.cls 在 `amsthm` 加载时会定义这些环境；`thusetup.tex` 已经加载 `amsthm`。

### 数学公式

- Typst 的 `k/m` 转成上下分式，`sqrt(k/m)` 转为 `\sqrt{\frac{k}{m}}`。需要斜线时用 `k slash m`。
- 独立公式前不再生成空段。相邻行间公式采用单倍行框，段前段后各 6 磅。高分式、矩阵等按实际高度扩展。
- 普通表、长表及带伸缩列的长表统一采用 11 磅字。样张单倍行框约 15.6 磅，上下默认各留 3 磅。

支持的常用构造：

- 上下标：`x_1^2`、`x_(i+1)`、`sum_(i=1)^n`
- 分式/根式/组合数：`frac(a,b)`、`sqrt(x)`、`root(n,x)`、`binom(n,k)`
- 大型运算符：`sum`、`product`、`integral`、`lim`
- 分段/矩阵/多行：`cases(...)`、`mat(...)`、`vec(...)`、`&` + `\`
- 绝对值/范数/取整：`abs(x)`、`norm(x)`、`floor(x)`、`ceil(x)`
- 重音：`hat`、`tilde`、`dot`、`ddot`、`bar`、`overline`、`underline`、
  `overbrace`、`underbrace`、`arrow`
- 字体：`bold`（拉丁字母 → `\mathbf`，希腊字母 → `\boldsymbol`）、
  `italic`、`upright`、`cal`、`bb`、`frak`、`sans`、`mono`、`op`
- `dif` → `\dif`（由 `thusetup.tex` 定义）
- 直接输入的 Unicode 希腊字母和 `∞ ∂ ∇ ≤ ≥ ≠ ± →` 等也会映射

未识别的数学函数/符号会在报告里报错并给出行号，不会静默生成错误公式。

### 简历与成果

`简历和成果` 里的成果列表可以写成 Typst 的 `+` 列表，也可以写成
`1. ...`、`1、...` 这样的编号段落；转换器都会生成 thuthesis 的
`achievements` 环境（`\item`）。

## 写作组件及外部数据

- `#equation` 的 numbered 和 tag 分别使用 equation* 和 tag。`#refs` 按标签顺序合并连续引用。定理、引理、命题和算法的标签位于环境内部。
- `#datatable` 在转换时读取 CSV 或 XLSX，写入静态表格。XLSX 依赖 openpyxl，更新数据后重新运行转换。`#landscape` 使用 pdflscape。
- `#symbol`、`#abbr` 从 matter/terms.json 读取；数学模式中可用 `symbol("mass")`。`#qty` 使用 siunitx。数学快捷命令的映射见 [math_convert.py](typ2thu/math_convert.py)。
- `#todo`、`#added`、`#deleted`、`#replaced` 以 metadata.typ 的写作模式为准。草稿、修订版另生成 edits.tex；定稿不导入。使用独立输出目录隔离盲审稿。
- 普通示例见 [research.typ](../chapters/research.typ)，扩展示例见 [workbench.typ](../chapters/workbench.typ)。从项目根目录运行 `rtk proxy python -m pip install openpyxl pymupdf` 安装工作簿和成品检查依赖。

## 不支持、会明确报错的写法

- `#let` / `#import` / `#include` / 条件 / 循环 / 自定义函数
- `#lorem`、未映射的 `#sym.*`
- 未识别的数学函数或符号
- SVG 图片（XeLaTeX 需要额外宏包；请导出 PDF/PNG）
- 代码清单（thuthesis 没有对应环境）

以下 Typst 样式规则会被**忽略并给出警告**，不会中断转换：

- `#set ...`：纯排版设置（对齐/字号/间距等），版式以 thuthesis 为准
- `#show "X": [...]` / `#show regex(...): [...]`：文本替换/格式化规则；
  转换器保留源码原文，不应用替换结果。如果替换后的文本是正文需要的，
  请直接写出格式化后的内容

转换器不会静默跳过内容：报告会给出 `文件:行号`，请在 Typst 源文件里改写，
或在 Python 的解析器里补充映射。

## 图片、文献与元信息

- 图片按章节文件解析路径，找不到时再相对项目根目录查找；复制到
  `figures/generated/`，生成的 LaTeX 用相对路径引用。
- `ref.bib` 复制为 `ref/refs-typst.bib`，并补齐 BibTeX 需要的别名字段：
  `journaltitle → journal`、`date → year`、`location → address`。原文件不改。
- 配置来自 `metadata.typ` 的 `settings`。转换器按 `main.typ` 中单行的 `#import "matter/abstract.typ": 摘要, 摘要_英` 等显式导入读取内容，也兼容旧版内联 `other_contents`。授权和声明由 ThuThesis 生成。
- `生成书脊` 优先于 profile 中的 `include_spine`。盲审时关闭书脊，匿名化封面并跳过个人材料。`输出模式` 映射至 print 或 electronic，自动模式采用 `双面打印`。
- 缺少的字段会在
  报告里提示。`导师` 需要能拆成“姓名 职称”（或直接写成“姓名, 职称”），
  转换器输出 `{姓名, 职称}`。
- 优先读取 `metadata.typ` 的 `学位层次`、`学位类型`、`学位名称`、`英文学位名` 和 `文献库`。旧项目未提供的层次、名称和文献路径由 profile 或 convert.toml 补充。学术学位用 discipline，专业学位用 professional-field。
- `合并图表清单`、`符号表`、`右页起章` 与 Typst 共用。生成的入口文件将 ThuThesis 7.7.1 英文封面左右页边距从 3.4 cm 调为 3.6 cm，升级后若日志出现 Check English cover margins，请按指南 §2.3.2 复核。
- 只将列在入口文件中的章节与前后置材料导入论文。盲审输出不引用个人材料，旧输出目录可能仍有先前的实名文件。分享时请检查最终 PDF。
- 声明页使用 thuthesis 的 `\statement` 固定文本；Typst 里的 `声明` 正文不迁移。

## 研究生模板扩展

- 主导师、副导师、联合导师分别对应 supervisor、associate-supervisor、co-supervisor。密级与年限对应 secret-level 和 secret-year。盲审过滤姓名、书脊、名单和评语。
- `#subequations` 转换为 amsmath 子公式组，手动换行的数学式使用 aligned。`公式清单` 由编号公式写入 loe。附录图表和公式默认排除，显式开启 `附录图表入清单` 后恢复。
- 三类分隔符分别映射到 figure、table、equation 的 number-separator。数学风格采用 ThuThesis 的 GB、ISO 或 TeX。Latin Modern Math 与 New Computer Modern Math 对应 lm、newcm。默认两端使用 Cambria Math。生成的 thusetup-typst.tex 在加载用户设置后选择数学字体。若 XeLaTeX 无法找到 Cambria Math，会在日志中提示并沿用原数学字体，提交前请核对。
- `#inlinecite` 与 `#supercite` 可覆盖数字引用样式。附录 `#apprefs` 逐条生成独立文献，标签和编号按所在附录组织，无需额外 BibTeX 编译。
- 评语依次生成为具名 comments 环境。简历中的各类成果使用 achievements，编号跨类别连续。
- 编译驱动记录每次 XeLaTeX 和 BibTeX 的退出码。即使生成了 PDF，存在失败轮次也会报告失败。

## 202605 分项样张

- 生成入口按 03 号通用授权书修订“其中包括但不限于”。密级决定 13 号公开或涉密声明。工程博士使用“类别”及英文 in 行，早期无类别的封面留空对应字段。
- `@AF2[15-17]`、`#inlinecite(<AF2>, supplement: [15-17])` 均将页码放在引文方括号外。不同页码的引用分开发出。
- 在生成的 BibTeX 副本中，report 映射为 techreport，thesis 按类型映射为 mastersthesis 或 phdthesis，以保留 [R] 和 [D] 标识。原始文献库保持不变。

## thuthesis 模板升级

```bash
# 1. 把新模板解压到 tools/template/thuthesis-<version>/，修改 tools/convert.toml
python tools/convert.py --check-template   # 2. 兼容性 + 当前副本同步状态
# 3. 按报告修改 tools/thuthesis_profile.toml 或 tools/typ2thu/emit_*.py 中的映射
python tools/convert.py --no-compile       # 4. 生成并自动同步模板文件
python -m unittest discover tools/tests    # 5. 回归测试
python tools/convert.py                    # 6. 编译验证
```

同步只会更新类/样式/logo 文件；`tools/latex-thesis/thusetup.tex` 由你维护。
如果新模板的 `thusetup.tex` 增加了宏包或修改了宏定义，报告会提示，需要你手动合并。

兼容性检查会：

- 读取 `thuthesis.cls` 的 `\ProvidesClass` 版本；
- 扫描 `\newcommand` / `\newenvironment` / `\newtheorem` / `\usepackage`；
- 校验转换器用到的命令和环境；
- 报告缺失项及处理建议。

转换器**不会**自动向 `thusetup.tex` 添加宏包或宏。

## Typst 版本

- 本机已验证 Typst 0.15.1，本工具不依赖 Typst 运行时做转换。
- 标记与数学语法在 0.14/0.15 间稳定；0.15 的破坏性变更（路径反斜杠、HTML
  `box`/`block`、`path`/`pattern` 元素等）不影响本转换器。
- 数学函数白名单按 0.15 维护；遇到新函数请补 `tools/typ2thu/math_convert.py`。
- 可用 `--check-typst` 用本机 Typst 编译源文件，确认源码有效。

## 目录结构

```
tools/
  README.md                  # 工具入口说明
  CONVERSION.md              # 本文档
  convert.py                 # 入口
  convert.toml               # 路径与输出配置
  thuthesis_profile.toml     # thuthesis 字段/环境/文献映射
  template/                  # thuthesis 模板快照（LPPL 1.3c）
    README.md
    thuthesis-v7.7.1/
  typ2thu/
    typst_parser.py          # 标记/表达式/内容块解析
    math_convert.py          # Typst 数学 → LaTeX 数学
    emit_latex.py            # 正文 LaTeX 生成 + label 注册
    emit_meta.py             # 元信息、前后置内容、主文件
    bib.py                   # BibTeX key 与字段兼容
    assets.py                # 图片复制与格式检查
    template_check.py        # thuthesis 能力扫描
    template_sync.py         # 模板源同步/版本更新
    profile.py               # thuthesis_profile.toml
    compile.py               # xelatex/bibtex 驱动
    report.py                # 转换报告
    config.py / errors.py / source.py / model.py / cli.py
  tests/                     # 单元测试 + 端到端编译测试
  latex-thesis/              # 生成的 LaTeX 项目（只保留 thusetup.tex 入库）
  conversion-report.md       # 生成的报告（忽略）
```

## 设计边界

- 转换器解析的是 Typst 的**源码子集**，不执行 Typst。
- **排版以 thuthesis 为准**：Typst 模板的页边距、字体、行距、标题间距、
  页眉页脚、封面排版、`#set`/`#show` 样式规则都不会转换；只取正文内容与语义。
- 语义优先：保证内容、编号、引用关系正确；不保证与 Typst PDF 分页一致。
- 生成物只使用 thuthesis 已定义的命令/环境；模板没有的东西一律报告，由你处理。
