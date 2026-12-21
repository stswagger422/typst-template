# 清华大学学位论文 Typst 模板 - 使用手册

## 目录

- [清华大学学位论文 Typst 模板 - 使用手册](#清华大学学位论文-typst-模板---使用手册)
  - [目录](#目录)
  - [1. 概述](#1-概述)
  - [2. 环境准备](#2-环境准备)
    - [字体要求](#字体要求)
  - [3. 项目结构](#3-项目结构)
  - [4. 快速上手](#4-快速上手)
    - [编译整篇论文](#编译整篇论文)
    - [独立编译单个章节](#独立编译单个章节)
    - [生成 LaTeX 工程](#生成-latex-工程)
  - [5. 配置论文信息](#5-配置论文信息)
    - [基本信息](#基本信息)
    - [关键词](#关键词)
    - [名单设置](#名单设置)
    - [格式选项](#格式选项)
    - [摘要、致谢等前置后记内容](#摘要致谢等前置后记内容)
  - [6. 编写正文](#6-编写正文)
    - [6.1 创建章节](#61-创建章节)
    - [6.2 标题与段落](#62-标题与段落)
    - [6.3 图片](#63-图片)
    - [6.4 表格](#64-表格)
    - [6.5 公式](#65-公式)
    - [6.6 引用](#66-引用)
    - [6.7 文献引用](#67-文献引用)
  - [7. 章节目录](#7-章节目录)
  - [8. 参考文献](#8-参考文献)
  - [9. 定制样式](#9-定制样式)
    - [9.1 字体切换](#91-字体切换)
    - [9.2 页边距调整](#92-页边距调整)
    - [9.3 章节标题样式](#93-章节标题样式)
  - [10. 高级用法](#10-高级用法)
    - [10.1 独立编译章节](#101-独立编译章节)
    - [10.2 盲审版本](#102-盲审版本)
    - [10.3 整理论文](#103-整理论文)
    - [10.4 检查 PDF](#104-检查-pdf)
    - [10.5 工科论文组件](#105-工科论文组件)
    - [10.6 外部数据与横向长表](#106-外部数据与横向长表)
    - [10.7 符号、缩略语和单位](#107-符号缩略语和单位)
    - [10.8 草稿、修订与定稿](#108-草稿修订与定稿)
    - [10.9 章节导出、统计与提交检查](#109-章节导出统计与提交检查)
  - [11. 转换为 LaTeX](#11-转换为-latex)
    - [11.1 准备环境](#111-准备环境)
    - [11.2 转换与编译](#112-转换与编译)
    - [11.3 查看和使用生成文件](#113-查看和使用生成文件)
    - [11.4 转换范围与排错](#114-转换范围与排错)
  - [12. 常见问题](#12-常见问题)
    - [Q: 编译报错 "font not found"](#q-编译报错-font-not-found)
    - [Q: 如何更改参考文献格式？](#q-如何更改参考文献格式)
    - [Q: 图表编号不连续或重置](#q-图表编号不连续或重置)
    - [Q: 目录页码不正确](#q-目录页码不正确)
    - [Q: 如何添加子图/子表？](#q-如何添加子图子表)
    - [Q: 如何导出为 Word 格式？](#q-如何导出为-word-格式)

---

## 1. 概述

本模板是基于 [Typst](https://typst.app/) 的清华大学研究生学位论文模板，参照 **《研究生学位论文写作指南（202605）》** 编写。Typst 是一种新兴的标记式排版系统，相比 LaTeX 具有以下优势：

- **编译速度快**：秒级编译，无需等待
- **语法简洁**：类 Markdown 语法，学习成本低
- **实时预览**：配合 VS Code 扩展可边写边看
- **包管理**：内置包管理器，无需手动安装宏包

## 2. 环境准备

在 VS Code 中安装 [Tinymist](https://marketplace.visualstudio.com/items?itemName=myriad-dreamin.tinymist) 扩展，即可获得语法高亮、自动补全、实时预览等功能。

### 字体要求

本模板默认使用 Windows 系统字体（宋体、黑体、楷体、仿宋、Times New Roman、Arial、Cambria Math）。在 Linux/macOS 下可切换为开源字体（Fandol 系列）：

```typst
// 在 metadata.typ 中切换
字体: 开源字体,  // 改为 开源字体 而非 Win字体
```

## 3. 项目结构

```
.
├── main.typ                 # 主入口文件，组织全文
├── thu-thesis.typ           # 模板核心库（字体、样式、辅助函数）
├── metadata.typ             # 用户配置
├── matter/                  # 摘要、符号表、附录与其他材料
├── src/                     # 字体、编号、页面和正文组件
├── ref.bib                  # 参考文献数据库 (BibLaTeX 格式)
├── guide.md                 # 快速入门指南
├── MAPPING.md               # 模板与写作指南详细映射表
├── README.md                # 项目介绍
├── MANUAL.md                # 本文件
├── data/                    # 外部 CSV 和 Excel 数据
├── tools/
│   ├── thesis.py            # 全文编译、章节导出、统计与检查
│   ├── convert.py           # Typst 转 LaTeX 入口
│   ├── convert.toml         # 输入、输出和模板路径
│   ├── thuthesis_profile.toml  # 字段映射及默认值
│   ├── template/            # 随附的 ThuThesis 模板
│   ├── latex-thesis/        # 生成的 LaTeX 工程
│   └── check_format.py      # Typst PDF 排版抽查
├── chapters/
│   ├── _common.typ          # 章节公共导入模块
│   ├── intro.typ            # 示例教程章节
│   ├── chapter1.typ         # 公式和子图示例
│   ├── research.typ         # 工科论文示例
│   └── workbench.typ        # 可选的高级示例
└── images/
    └── tupianhint.png       # 示例图片
```

## 4. 快速上手

### 编译整篇论文

在 VS Code 中打开 `main.typ`，按 `Ctrl+K V` 打开实时预览，或右键选择 **Typst: Show PDF**。

### 独立编译单个章节

打开 `chapters/` 下的章节 `.typ` 文件，同样按 `Ctrl+K V` 即可单独预览该章。

Tinymist 扩展会在保存文件时自动编译刷新，无需手动操作。

### 生成 LaTeX 工程

在 `main.typ` 所在目录运行 `rtk proxy python tools/convert.py`，即可生成 LaTeX 源码和 `tools/latex-thesis/main-typst.pdf`。环境准备和只导出源码的方法见[第 11 节](#11-转换为-latex)。

## 5. 配置论文信息

所有论文元信息均在 `metadata.typ` 中配置。

### 基本信息

```typst
#let settings = (
  字体: Win字体,              // 或 开源字体
  
  学位层次: "博士",
  学位类型: "学术",
  学位名称: "工学博士",
  
  作者名: "某某某",
  作者_英: "Some Guy",
  
  论文题目: [论文题目],
  论文题目_书脊: "论文题目（不含换行）",  // 用于书脊
  论文题目_英: "English Title",
  
  院系: "计算机科学与技术系",
  英文学位名: "Doctor of Philosophy",
  专业: "计算机科学与技术",
  专业_英: "Computer Science and Technology",
  
  导师: "某某某 教授",
  导师_英: "Professor Some Prof",
  副导师: none,                // 无副导师则设为 none
  副导师_英: none,
  
  日期: datetime.today(),      // 自动使用当前日期
)
```

学位层次决定英文封面的 Dissertation 或 Thesis。切换学位时须同步填写以下字段，专业学位的具体中英文名称以院系公布的名称为准。

| 学位层次 | 学位类型 | 学位名称示例 | 英文学位名示例 |
|---|---|---|---|
| 博士 | 学术 | 工学博士 | Doctor of Philosophy |
| 硕士 | 学术 | 工学硕士 | Master of Science |
| 硕士 | 专业 | 电子信息硕士 | Master of Electronic Information |

专业学位的 `专业`、`专业_英` 填专业领域，无专业领域时留空字符串。无指导小组时使用 `指导小组名单: ()`，全隐名评阅时使用 `公开评阅人名单: ()`。盲审送审稿另设 `盲审版本`。

工程博士按 01 号样张分两种情况。`学位类型` 设为“专业”，`学位名称` 设为“工程博士”，`英文学位名` 为“Doctor of Engineering”。2020 级及以后将类别填入 `专业` 和 `专业_英`，例如“电子信息”和“Electronic and Information Engineering”。2019 级及以前按对应样张把这两个字段留空。工程硕士旧版字段使用“工程领域”。其他专业硕士如有专业领域，英文封面在姓名下方用括号显示。

中文题名最多两行；需要控制断行时，可在题名内容块中使用 Typst 的手动换行。请检查两行词组是否完整。导师姓名和职称间使用空格，例如 `"王某某 教授"`，姓名不超过四字时与作者名等宽。

在 `metadata.typ` 中填写 `联合导师` 和 `联合导师_英`，例如 `"王五 教授"` 和 `"Professor Wang"`。副导师与联合导师至多选一位。盲审自动省略二者。密级为空时不显示标记，若需标注则同时填写 `密级` 和正整数 `保密年限`，例如 `密级: "内部", 保密年限: 3`。填写密级会使用 13 号涉密声明，留空使用公开声明。密级标记不会给文件加密。

`生成书脊` 默认为 false。标题用 `论文题目_书脊`，`书脊作者: auto` 取作者名，`书脊字体` 可选宋体、黑体、楷体或仿宋，`书脊字号: auto` 按博士 16pt、硕士 15pt 设置，也可直接填 14pt 等长度。

### 关键词

```typst
关键词: ("Typst", "清华大学", "学位论文"),
关键词_英: ("Typst", "Tsinghua University", "Thesis"),
```

### 名单设置

```typst
指导小组名单: (
  "张三", "教授", "清华大学",
  "李四", "副教授", "清华大学",
),

公开评阅人名单: (
  "赵六", "教授", "清华大学",
),

答辩委员会名单: (
  "主席", "周一", "教授", "清华大学",
  "委员", "吴二", "教授", "清华大学",
  "", "郑三", "研究员", "中国科学院",
  "秘书", "陈六", "副研究员", "清华大学",
),
```

### 格式选项

```typst
参考文献格式: "gb-7714-2015-numeric",  // 国标格式
文献库: "ref.bib",
目录深度: 3,                // 目录显示到三级标题
输出模式: "自动",           // 或 "打印"、"电子"
双面打印: false,             // 自动模式下决定是否插入空白背页，正文从右页开始
生成书脊: false,             // 两种输出共用
盲审版本: false,             // 是否启用盲审封面
插图清单: true,              // 是否生成插图清单
附表清单: true,              // 是否生成附表清单
代码清单: false,             // 是否生成代码清单
合并图表清单: false,
符号表: true,
右页起章: false,             // 章节是否从奇数页开始
```

`输出模式` 同时控制 Typst 和 ThuThesis。设为“自动”时沿用 `双面打印`，显式选择“打印”或“电子”时覆盖该开关。打印模式下，前四部分各从右页开始，正文首页同样从右页开始。`右页起章` 可进一步让每章从右页开始。插图和附表清单都开启时，`合并图表清单` 可把它们排在同一个标题下。`符号表` 控制符号和缩略语说明。

### 摘要、致谢等前置后记内容

直接修改下列文件中已有的 `#let` 内容块。关键词仍在 `metadata.typ` 的 `settings` 中配置。

| 文件 | 内容 |
|---|---|
| `matter/abstract.typ` | 中文摘要、英文摘要 |
| `matter/notation.typ` | 符号和缩略语 |
| `matter/appendix.typ` | 附录，图片路径相对于该文件 |
| `matter/acknowledgements.typ` | 致谢 |
| `matter/resume.typ` | 简历和学术成果 |
| `matter/reviews.typ` | 指导教师、指导小组、联合指导教师和评审小组评语，答辩委员会决议书 |
| `matter/statements.typ` | 2026 通用授权说明、公开与涉密声明 |

在 `matter/reviews.typ` 中把不需要的评语设为 `[]`，可以同时填写多种评语。每项会自动生成标题和篇眉。授权书和声明沿用文字页面，签字版在最终 PDF 中替换。

在 `matter/resume.typ` 中用三级标题分隔不同类别，每项成果使用 `+` 枚举，编号在各类别间连续递增。

## 6. 编写正文

### 6.1 创建章节

在 `chapters/` 目录下创建 `.typ` 文件，使用以下模板：

```typst
// chapters/my_chapter.typ
#import "_common.typ":*
#show: doc => chapter_conf(..settings, doc: doc)

#let main = [
  = 第一章标题

  正文内容……

  == 第一节

  小节内容……
]

#main
#bilingual-bibliography(read("../" + settings.文献库, encoding: none), full: false, style: settings.参考文献格式)
```

然后在 `main.typ` 中导入：

```typst
#import "chapters/my_chapter.typ": main as my_chapter
#my_chapter
```

### 6.2 标题与段落

```typst
= 一级标题（章标题）   // 三号黑体居中
== 二级标题（节标题）  // 四号黑体左对齐
=== 三级标题          // 中四黑体左对齐
==== 四级标题         // 小四黑体左对齐
```

- 段落首行自动缩进 2 个汉字符
- 行距固定 20pt
- 正文使用小四宋体
- 强调文字使用 `_楷体_`（中文）或 `*斜体*`（英文）

### 6.3 图片

**简单插图（推荐）：**

```typst
#tupian(
  body: "images/图片文件.png",   // 图片路径
  width: 70%,                     // 图片宽度
  caption: [图题文字],            // 图题
  legend: [说明文字],             // 可选：图注说明
  label: <图标签>,                // 可选：用于引用
)
```

**组合图与子图引用**

单图的 `body` 为图片路径，默认占行宽的 70%。组合图的 `body` 为数组，每项填写 `image` 和 `caption`，需要单独引用的子图另加 `label`。图片路径相对于项目根目录。

```typst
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
```

- 总图使用一个图号，插图清单只列总图题。子图从左到右、从上到下编号，每组从 (a) 重新开始。例如总图为图 2.1 时，`@fig-time` 显示为图 2.1(a)。
- `columns` 默认为 2。四幅图配两列即为 2×2，设为 1 可纵向排列。列距 `column-gutter` 默认 12pt，行距 `row-gutter` 默认 10pt。
- 外层 `width` 控制整组宽度，默认 100%。子图的 `width` 相对于分配给它的列宽，例如 `(image: "images/waveform.png", width: 85%, caption: [时域波形])`。
- 一组最多 26 幅，图、题和图注保持在同一页。超高时请缩小宽度或分组。需要转换 LaTeX 时用字面量填写参数，详见[转换说明](tools/CONVERSION.md)。

**自定义插图：**

```typst
#figure(
  image("images/图片.png", width: 60%),
  caption: [图题],
) <my-figure>
```

### 6.4 表格

**三线表（推荐）：**

```typst
#biaoge(
  caption: [表题],
  body: [
    | 列1           | 列2      | 列3      |
    | ------------- | -------- | -------- |
    | 数据1#super[a] | 数据2    | 数据3    |
    | 数据4         | 数据5    | 数据6    |
  ],
  note: [#super[a] 第一条表注说明。],
  label: <表标签>,
)
```

三线表支持跨页自动生成"续表"题头，以及单元格合并（`^` 垂直合并、`<` 水平合并）。

**调整列宽与对齐**

下面的三列表格占正文宽度的 90%。第一列固定为 3 cm，扣除列间距和第一列后，数值列和说明列按 1∶2 分配剩余宽度。

```typst
#biaoge(
  caption: [试验参数],
  width: 90%,
  columns: (3cm, 1fr, 2fr),
  align: (center, right, left),
  column-gutter: 6pt,
  inset: (x: 4pt, y: 3pt),
  body: [
    | 参数 | 数值 | 说明 |
    | --- | --- | --- |
    | 转速 | 3000 | 转子工作转速（r/min） |
    | 质量 | 12.5 | 转子质量（kg） |
  ],
  note: [数值为示例。],
  label: <tab-parameters>,
)
```

| 参数 | 用法 |
|---|---|
| `columns` | 每列一个值，列数与表头一致。`(1fr, 1fr, 2fr)` 按比例分配，`(20%, 30%, 50%)` 按百分比分配，`(auto, 3cm, 1fr)` 让首列适应内容、末列填满余量 |
| `align` | 可写单个 `left`、`center`、`right` 或逐列指定。表头和数据采用相同对齐，表题始终居中 |
| `width` | 可用 `90%` 或 `12cm`。仅指定整体宽度时各列等宽。要填满目标宽度，至少给一列 `1fr`，或让百分比之和为 100% |
| `column-gutter` | 相邻列之间的额外空白。指定列宽或表宽时默认 0pt；两者均省略时保留原来的 1.5em |
| `inset` | 单元格内边距，默认 `(x: 1em, y: 3pt)`。也可用 `4pt` 同时指定四边 |

列宽包含单元格内边距。百分比按扣除全部列间距后的宽度计算。固定宽度不随表宽缩放，例如 `columns: (3cm, 4cm, 8cm)` 正好占满 15 cm 版心，额外增加列间距时需要相应减小固定列宽。省略全部新参数时仍按内容自动定宽。

上述写法可与 `note`、合并单元格、Typst 自动续表共用。LaTeX 转换范围见[列宽映射说明](tools/CONVERSION.md#三线表列宽)。

**表注：** `note:` 参数接受两种形态，表注与表格等宽、左缘对齐，排在表格底线之下，五号字；表格跨页时表注始终紧跟最后一行，不会单独落到下一页。转 LaTeX 时自动转为 `threeparttable` 的 `tablenotes` 环境。

```typst
// 字典形态：与单元格内的 #super[a] 上标标记一一对应，每条独立成条，
// 上标作标签（缩进 0.8 字符），正文与续行从 1.5 字符起——即 threeparttable 默认的表注版式
#biaoge(
  caption: [表题],
  body: [
    | *名称*        | *数值* |
    | ------------- | -----: |
    | 数据#super[a] | 1      |
  ],
  note: (a: [第一条说明。], b: [第二条说明。]),
  label: <表标签>,
)

// 内容形态：整体说明，自动添加“注：”前缀，正文与续行缩进 2.5 字符
#biaoge(
  caption: [表题],
  body: [
    | *甲* | *乙* |
    | ---- | ---- |
    | 1    | 2    |
  ],
  note: [数据为示例数据。],
  label: <表标签>,
)
```

不需要表注时省略 `note:` 参数即可。

**自定义表格：**

```typst
#figure(
  table(
    columns: (1fr, 1fr, 1fr),
    [标题1], [标题2], [标题3],
    [数据1], [数据2], [数据3],
  ),
  caption: [表题],
)
```

### 6.5 公式

```typst
// 行内公式
$E = mc^2$

// 行间公式（自动编号）
$ E = mc^2 $ <eq:energy>

// 运算符后手动换行，& 指定对齐点
$ f(x) &= (x + 1)^2 + \
       &quad (x - 1)^2 \
       &= 2 x^2 + 2 $ <expanded>

// 一组使用一个主编号，各行可单独引用
#subequations((
  (body: $x = r cos theta$, label: <component-x>),
  (body: $y = r sin theta$, label: <component-y>),
))
```

每个子公式组可写 1–26 行。例见 [chapter1.typ](chapters/chapter1.typ)。`@component-x` 生成“式（2.3a）”。附录使用“式（A.1）”。`公式清单: true` 列出编号公式与页码，包含每个子公式，不包含行内数学内容。

`图编号分隔符`、`表编号分隔符`、`公式编号分隔符` 分别接受 `"."` 或 `"-"`，标题层级保持点号。与 ThuThesis 一致，默认不将附录图、表或公式收入清单。需要时设 `附录图表入清单: true`。

`数学字体: auto` 使用当前字体方案的数学字体。默认使用 Cambria Math，正式稿请确认两端均已安装。也可指定 Latin Modern Math 或 New Computer Modern Math。数学风格选项控制常用数学符号，具体字形取决于字体。

| 风格 | 大写希腊字母 | 偏微分 | 不等号 | 实部、虚部 |
|---|---|---|---|---|
| GB | 斜体 | 正体 | 斜底 | Re、Im |
| ISO | 斜体 | 正体 | 平底 | Re、Im |
| TeX | 正体 | 斜体 | 平底 | ℜ、ℑ |

### 6.6 引用

**引用图表、公式、章节：**

在被引用内容后添加标签，然后用 `@` 引用：

```typst
#tupian(caption: [实验结果], label: <实验结果>, ..)

// 引用处：
如 @实验结果 所示……
```

引用自动生成中文前缀："图 1.1"、"表 1.1"、"式（1.1）"、"第 1 章"、"第 1.1 节"。

### 6.7 文献引用

使用 Zotero + Better BibTeX 插件导出 BibLaTeX 格式文献库，放入 `ref.bib`：

```bib
@article{AF2,
  title={Improved prediction of protein-protein interactions using AlphaFold2},
  author={Bryant, Patrick and Pozzati, Gabriele and Elofsson, Arne},
  journal={Nature Communications},
  year={2022},
}
```

在正文中引用：

```typst
如 @AF2 所述……
```

`引用样式` 默认“上标”，也可设为“行内”。单处可用 `#inlinecite(<AF2>)` 和 `#supercite(<AF3>)`，覆盖默认数字引用样式。

附录独立文献请参考 [matter/appendix.typ](matter/appendix.typ)。每个附录末尾调用一次 `#apprefs`，按数组顺序生成 [A.1]、[A.2]、[B.1] 等。条目提供唯一标签和排好的正文内容，引用使用 `@app-guide` 等标签。独立条目不进入正文文献库，也不会自动解析 BibTeX。普通 `@AF2` 仍引用正文文献。

**连续编号和页码**  默认数字样式中，`@AF2 @AF3` 显示为 [1-2]。重复引用注明页码时用 `@AF2[15-17]` 或 `#inlinecite(<AF2>, supplement: [15-17])`，页码显示在方括号外。参考文献本身的页码仍填在 BibTeX 的 pages 字段。

学位论文和报告请保留 school 或 institution，已有 publisher 时优先使用。专利国别建议填 location，专利号单独填 number。国别缺失时只对 CN 加数字开头的专利号补“中国”，其他国家请填写完整。以上处理在排版时完成，不修改文献源文件。

## 7. 章节目录

在独立编译章节时，可通过参数控制是否在正文前显示章节目录：

```typst
#show: doc => chapter_conf(..settings, doc: doc, 显示章节目录: true)
```

启用后会在正文前自动生成"目　录"页面，且页码从正文重新开始计数。

## 8. 参考文献

参考文献在 `main.typ` 末尾统一生成：

```typst
#import "src/pages/bilingual-bibliography.typ": bilingual-bibliography
#bilingual-bibliography(
  read(settings.文献库, encoding: none),
  full: false,
  title: "参考文献",
  style: settings.参考文献格式,
)
```

- 样式默认为 `gb-7714-2015-numeric`（GB/T 7714-2015 顺序编码制）
- 参考文献表为五号宋体，行距固定 16pt，悬挂缩进 1 cm
- 参考文献段前 3pt，段后 0pt

## 9. 定制样式

### 9.1 字体切换

```typst
// Windows 字体（默认）
字体: Win字体,

// 开源字体（Linux/macOS）
字体: 开源字体,
```

另有 `思源字体`（Noto Serif SC、Noto Sans SC）和 `预览字体`（Libertinus Serif、Noto SC、New Computer Modern Math）。须在本机安装相应字体。提交版请使用学校指定字体。

### 9.2 页边距调整

在 `thu-thesis.typ` 的 `conf` 函数中修改 `set page(margin: ...)`：

```typst
set page(margin: (top: 3cm, bottom: 3cm, left: 3cm, right: 3cm))
```

### 9.3 章节标题样式

各级节标题的固定行距均为 20 pt，段后空 6 pt。节标题后接普通正文时，从标题末行基线量到正文首行基线应为 26 pt。不要另外插入空行或手动垂直间距。

在 `src/styles/document.typ` 的 `heading_style_handler` 函数中调整字号和间距：

```typst
// 一级标题：三号黑体居中，段前24pt，段后18pt
heading_helper(it, 字号.三号, 24pt, 18pt)

// 二级标题：四号黑体左对齐，段前24pt，段后6pt
heading_helper(it, 字号.四号, 24pt, 6pt)
```

## 10. 高级用法

### 10.1 独立编译章节

每个章节文件可独立编译预览，方便写作时聚焦单一章节：

```bash
typst compile chapters/chapter1.typ
```

章节文件通过 `#import "_common.typ":*` 导入模板函数，通过 `chapter_conf` 应用样式。

### 10.2 盲审版本

将 `metadata.typ` 中的 `盲审版本` 设为 `true` 即可生成盲审封面：

```typst
盲审版本: true,
```

两种输出均替换封面作者和导师姓名，省略书脊、名单、授权页、致谢、声明、简历与评议材料。正文、附录、引用和图片中的身份信息需自行核对。只提交核对过的 PDF，转换目录可能保留此前正式版的文件。

### 10.3 整理论文

按章节文件组织正文，在 `main.typ` 中按顺序导入：

```typst
#import "chapters/intro.typ": main as intro
#intro

#import "chapters/chapter1.typ": main as chapter1
#chapter1

// 添加更多章节……
```

### 10.4 检查 PDF

安装 PyMuPDF 后，在根目录编译论文，再运行下列命令。

```powershell
rtk typst compile main.typ main.pdf
rtk proxy python tools/check_format.py main.pdf --report format-report.md
```

对打印版加 `--print` 检查单面材料的背页和右页起始。加 `--strict` 时发现问题返回非零。检查器读取 Typst PDF 的书签、字形和坐标，检查纸张、页码、篇眉页脚、摘要、关键词、委员会名单、致谢、声明，并抽查正文和文献缩进。摘要按提取字符估算，复杂公式和特殊符号需要人工核对。正式稿请更换示例摘要，检查中英文内容和关键词的对应关系。

### 10.5 工科论文组件

[工科论文示例](chapters/research.typ) 已接入 `main.typ`。使用 `#import "_common.typ": *` 导入组件。需要试用 Excel、横向页、跨行子图和修订时，在 `#research` 后、参考文献前增加以下两行。正式写作时可移除示例章节。

```typst
#import "chapters/workbench.typ": main as workbench
#workbench
```

**编号与引用**

Typst 原生支持 `math.equation` 的 `numbering: none` 和自定义编号函数。下面的接口同时处理公式清单、引用和 LaTeX 转换，不需要 i-figured。

```typst
#equation(body: $x = 0$, numbered: false)
#equation(body: $v = 0$, tag: "IC", label: <initial-condition>)
$ x = a $ <left-eq>
$ y = b $ <right-eq>

由 @initial-condition 和 #refs(<left-eq>, <right-eq>) 可知……
```

不编号公式不接受标签。自定义编号只写括号内的值，不占用自动序号。编号公式和子公式可进公式清单。变量解释直接在下一个自然段写“式中，……”即可。

`#refs` 按传入顺序合并相邻编号，使用同类标签，不要混放图片和表格。普通图、表、公式、子图、章节和定理均可引用。相邻两图显示为“图 3.1～3.2”，不连续项用顿号或“和”连接。子图范围须属于同一组图。请使用正文中的标签，不要传文献键。

```typst
#theorem(title: [对称性], label: <thm-sym>)[实对称矩阵的特征值均为实数。]
#proof[在此写出证明。]
#algorithm(
  caption: [计算频率], label: <alg-frequency-example>,
  input: [质量与刚度], output: [频率],
  steps: ([读入参数], [计算并返回结果]),
)
由 @thm-sym 可知……计算步骤见 @alg-frequency-example 。
```

算法沿用 `#algorithm` 接口，Typst 采用 [algorithmic 1.0.7](https://typst.app/universe/package/algorithmic/)，首次编译时需下载该包。两端均使用三线布局、中文输入输出和步骤行号。指南没有单独规定算法样式，模板采用正文的 12 pt 字号和 20 pt 行距。嵌套条件和循环中的关键字要用引号，例如 `("if": [$x > 0$], then: ([处理正值],), "else": ([处理其余值],))`，见[完整示例](tools/CONVERSION.md#算法)。

定理、引理、定义、推论、命题、假设、公理、猜想、例、注和算法分类型按章计数。证明无单独编号。数学模式内可直接使用下列写法。

```typst
$ matbold(M) ddot(x) + vecbold(f) $
$ diff(t), quad deriv(x,t), quad pderiv(x,t) $
$ trans(M), quad inv(M), quad norm(x), quad diag(a,b), quad real(z), quad imag(z) $
```

**不规则子图**

`#tupian` 的 `columns` 可填列数，也可用 `(2fr, 1fr)` 等列宽数组。分图按行填入空位。`colspan` 和 `rowspan` 默认均为 1，子图 `width` 相对于它占用的区域，`height` 可用固定长度。`fit` 取 `"contain"`（完整显示）、`"cover"`（填满指定框）或 `"stretch"`（拉伸）。`align` 可用 left、center 或 right。见 [完整示例](chapters/workbench.typ)。

```typst
#tupian(
  columns: (2fr, 1fr), caption: [信号对照], label: <panel-group>,
  body: (
    (image: "images/waveform.png", caption: [时域], rowspan: 2, label: <wave>),
    (image: "images/spectrum.png", caption: [幅值谱], label: <amp>),
    (image: "images/spectrum.png", caption: [对照], label: <control>),
    (image: "images/waveform.png", caption: [全宽], colspan: 2, height: 3cm, fit: "contain"),
  ),
)
```

### 10.6 外部数据与横向长表

将 UTF-8 CSV 放到项目根目录下的 `data/`。接口每次编译重读文件，第一行作为表头。CSV 使用逗号分隔，数据中的逗号按 CSV 规则用双引号包裹。文本按字面量输出。`precision` 设置数据行中所有数值的小数位数，省略时保留读入的值。

```typst
#datatable(
  file: "data/results.csv", caption: [扫频结果], label: <scan-table>,
  columns: (1fr, 1fr, 1fr), precision: 3,
)
```

例如在 MATLAB 中，将仿真结果表 `results` 写入同一路径即可更新论文表格。

```matlab
writetable(results, fullfile(thesisRoot, 'data', 'results.csv'), 'Encoding', 'UTF-8');
```

Excel 文件使用 `.xlsx`。Typst 首次使用时需获取 `@preview/spreet:0.2.0`。转换到 LaTeX 时需要安装 `openpyxl`。`sheet` 可用从 0 开始的序号或工作表名称。读取表格值，不复制工作簿样式。含公式的工作簿请先在 Excel 中重算并保存。

```typst
#datatable(file: "data/example.xlsx", sheet: 0, precision: 2, caption: [工作簿数据])
```

**多级表头和局部横线**

`header-rows` 指表头数据行数，不含分隔线。`header-lines` 中每个三元组依次为第几行之后、起始列、结束列，均从 1 开始。Markdown 表格中的 `<` 合并到左侧，`^` 合并到上方。跨页时整个表头重复出现。

```typst
#biaoge(
  caption: [试验结果], header-rows: 2,
  header-lines: ((1, 2, 3),),
  body: [
    | 工况 | 振幅 | < |
    | --- | --- | --- |
    | ^ | 水平 | 垂直 |
    | A | 0.12 | 0.14 |
  ],
)
```

`#landscape[...]` 单独起横向页面，结束后恢复纵向。Typst 按内容自动续表。`long: true` 让 LaTeX 使用 longtable 或 xltabular，重复表头和续表题，末页输出表注。长表本身不要再放进不可拆分的块中。跨页处避免纵向合并单元格。

```typst
#landscape[
  #datatable(
    file: "data/results.csv", long: true, width: 95%,
    caption: [转速扫描], label: <wide-scan>,
    note: [数据来自本轮试验。],
  )
]
```

### 10.7 符号、缩略语和单位

编辑 [matter/terms.json](matter/terms.json)。`symbols` 下每个键包含 symbol、description、unit，`abbreviations` 下每个键包含 zh、en。符号使用字母或 Unicode 希腊字母，复合公式仍用数学模式。定义保留在一个文件中，正文举例如下。

```typst
转子质量为 #symbol("mass")，角速度为 #symbol("speed")。
$ symbol("mass") ddot(x) = F $
#abbr("AMB") 的控制器。再次使用 #abbr("AMB")。
#qty(3000, "r/min")、#qty(3.2e-5, "m")、#qty(25, "°C")、#qty(1.25, "mm", sig: 4)
```

启用 `符号表` 时，按拉丁字母、希腊字母和缩略语追加已调用的条目，保留 `matter/notation.typ` 的手写内容。直接写 `$m$` 不会登记。`缩略语展开` 可设为 `"全文"` 或 `"每章"`，首次调用给出中英文全称。`#qty` 将数值和单位保持在同一行；`precision` 指小数位数，`sig` 指有效数字，二者选一。复合单位可写 `"N/m"` 或 `"m/s^2"`。

### 10.8 草稿、修订与定稿

在 `metadata.typ` 中设置 `写作模式`。默认“定稿”。盲审使用定稿。修订标记适用于段落内的文字内容。

```typst
#todo[复核该处数据]
#added[新增内容]
#deleted[不再使用的内容]
#replaced[原句][修订后的句子]
```

| 模式 | 正文 | 末尾汇总 |
|---|---|---|
| 草稿 | 显示待办，采用修改后的文字 | 待办和修改记录 |
| 修订 | 新增标蓝、删除划线，显示待办 | 待办和修改记录 |
| 定稿 | 仅保留修改后的文字 | 无 |

可临时执行 `rtk typst compile --input mode=修订 main.typ review.pdf`。命令行覆盖只作用于本次 Typst 编译。LaTeX 转换读取 `metadata.typ`。定稿隐藏的待办仍由提交检查报告。

### 10.9 章节导出、统计与提交检查

在项目根目录运行。需要 Typst 0.15.1、Python 3.11+ 和 PyMuPDF。默认生成 `output/thesis.pdf` 和 `output/audit.md`。

```powershell
rtk proxy python tools/thesis.py
rtk proxy python tools/thesis.py --chapters 1,3
rtk proxy python tools/thesis.py --mode 修订 --chapters all --out output/review
rtk proxy python tools/thesis.py --submit --out output/final
rtk proxy python tools/thesis.py --submit --print --out output/print
```

`tools/thesis.py --print` 本次直接编译打印版并检查空白背页，不修改配置。`tools/check_format.py --print` 仅检查已生成的打印 PDF。提交检查还核对封面学位与导师字段、名单、授权书及后置材料。

先完整编译，再按正文目录导出 `chapter-01.pdf` 等文件。保留原始页码、图表编号和跨章引用文字。独立文件中指向其他章节的链接不能跳到被排除的页面。

报告按章统计估算字数、图、表、行间公式、引用文献种数，并汇总附录、待办与修订。还检查未使用和重复符号、重复标签、图表引用位置、文献字段和 DOI、位图分辨率、字体嵌入、页尾孤立标题、占位符、盲审姓名、单位间距及标点。无法解析的引用会由 Typst 中止编译，先按终端定位修复后再检查。

`--dpi 300` 是可调的位图提醒阈值。`--strict` 遇到报告问题返回非零；`--submit` 强制定稿并启用严格检查，未完成 TODO 也会触发失败。示例稿中的作者及简历占位内容会触发提交提醒。文字识别与版面规则属于抽查，图片中的姓名和未登记的变量仍需人工复核。不要把草稿目录、检查报告或论文源码直接作为盲审材料。

## 11. 转换为 LaTeX

日常在 Typst 中维护论文。需要 LaTeX 源码或 PDF 时，转换器读取 `main.typ`、`metadata.typ`、`matter/`、`chapters/` 和文献库，生成可独立编译的 ThuThesis 工程。两种输出共用论文内容，分页和换行可能不同。

### 11.1 准备环境

- **只导出源码**需要 Python 3.11 或更高版本。项目已附带 ThuThesis 7.7.1，无需另行下载模板。
- **生成 LaTeX PDF** 还需要 XeLaTeX、BibTeX 和模板依赖的宏包，建议安装完整的 TeX Live。
- **检查 Typst 源码**需要终端能调用 `typst`。仅安装编辑器预览扩展时，请另行确认命令行工具可用。

以下命令都在项目根目录（`main.typ` 所在目录）运行。示例使用本项目的 RTK 命令前缀，未安装 RTK 时去掉 `rtk proxy` 即可。

### 11.2 转换与编译

**生成源码和 PDF**，通常只需运行这一条命令。

```powershell
rtk proxy python tools/convert.py
```

转换器自动同步模板文件、生成源码、复制图片并整理文献库，然后依次运行 XeLaTeX、BibTeX 和两轮 XeLaTeX，最后写出转换报告。

**只导出 LaTeX 工程**，例如准备在另一台电脑上编译时，可跳过本机编译。

```powershell
rtk proxy python tools/convert.py --no-compile
```

此时已有的 PDF 可能来自上一次编译。请以本次报告中的编译状态为准。

| 需求 | 在 `tools/convert.py` 后追加的参数 |
|---|---|
| 只检查 Typst 源码能否编译 | `--check-typst` |
| 只检查 ThuThesis 兼容性和同步状态 | `--check-template` |
| 转换器有警告时也返回非零退出码 | `--strict` |
| 查看完整诊断 | `--verbose` |
| 使用已有 LaTeX 工程，跳过模板同步 | `--no-sync` |
| 指定另一份配置 | `--config tools/convert.toml` |

两种 `--check-…` 模式只做检查，需单独运行。正式导出时可组合使用 `--strict --verbose`。

### 11.3 查看和使用生成文件

默认输出目录为 `tools/latex-thesis/`。表中路径均相对于该目录。

| 文件或目录 | 用途 |
|---|---|
| `main-typst.tex` | 编译入口。在 LaTeX 编辑器中将它设为主文件 |
| `main-typst.pdf` | 本次成功编译的 PDF |
| `thusetup-typst.tex` | 从用户配置生成的题名、学位、导师及格式设置 |
| `thusetup.tex` | 用户维护的宏包和自定义命令。首次同步创建，后续同步保留 |
| `data/generated/` | 章节、摘要、附录和其他材料 |
| `figures/generated/` | 转换时复制的图片 |
| `ref/refs-typst.bib` | 为 BibTeX 整理的文献库副本 |

**转换报告**默认位于 `tools/conversion-report.md`，与 `convert.toml` 同级。报告记录诊断信息、编译结果、引用及图表统计。

**再次修改论文**时，编辑原始 Typst 文件或文献库后重新转换。自动生成的 `.tex` 和 `.bib` 会被重写。需要修改输出路径时编辑 [convert.toml](tools/convert.toml)，需要调整字段映射时编辑 [thuthesis_profile.toml](tools/thuthesis_profile.toml)。

**移交 LaTeX 源码**时，保留整个工程的相对目录结构，包括类文件、样式、图片和文献库。盲审模式不会清除以前生成的实名文件。若需移交盲审源码，请在配置副本中把 `thuthesis_root` 改为新的专用目录，重新生成并逐项检查。

### 11.4 转换范围与排错

转换器解析约定的 Typst 写法。标题、段落、图表与子图、公式与子公式、交叉引用、文献引用、算法、定理及前后置材料均有对应的 LaTeX 输出。自定义 `#set`、`#show` 以及循环动态生成的内容不能保证转换。需要双端输出时，优先沿用示例章节中的函数和字面量参数。

| 遇到的问题 | 处理方法 |
|---|---|
| Typst 预览正常，转换时提示不支持某种写法 | 从报告中的源文件和行号定位，按[支持的语法](tools/CONVERSION.md#支持的-typst-写法)改写 |
| 找不到图片或无法插入 SVG | 检查相对于章节文件和项目根目录的路径。两端共用时优先选择 PDF、PNG 或 JPEG |
| 引用未解析 | 检查标签是否唯一、文献键是否存在，以及 `metadata.typ` 中的 `文献库` 路径 |
| 找不到 XeLaTeX 或 BibTeX | 检查 TeX Live 和系统 PATH。只需要源码时使用 `--no-compile` |
| 已有 PDF，但报告显示编译失败 | 查看报告中失败的命令和 `tools/latex-thesis/main-typst.log` 中的首个错误，修复后重新转换 |

详细的语法映射、模板升级和兼容性说明见[转换工具说明](tools/CONVERSION.md)。

## 12. 常见问题

### Q: 编译报错 "font not found"

确保系统已安装所需中文字体，或在 `metadata.typ` 中切换为 `开源字体`。

### Q: 如何更改参考文献格式？

在 `metadata.typ` 中修改 `参考文献格式` 字段，支持 Typst 内置的多种格式，如 `"gb-7714-2015-numeric"`、`"apa"`、`"ieee"` 等。

### Q: 图表编号不连续或重置

模板已自动按章重置图表编号。如果手动使用了 `counter` 操作，需注意不要干扰自动计数。

### Q: 目录页码不正确

`chapter_conf` 中 `显示章节目录: true` 时，目录页不显示页码，正文从第 1 页重新开始。

### Q: 如何添加子图/子表？

子图使用 [组合图示例](chapters/chapter1.typ) 中的 `#tupian` 数组写法。子表仍需单独排版。

### Q: 如何导出为 Word 格式？

Typst 目前不支持直接导出为 Word。可通过编译为 PDF 后另存为 Word，或使用 Pandoc 转换。

---

> 更多信息请参阅 [Typst 官方文档](https://typst.app/docs/) 和 [《研究生学位论文写作指南（202605）》](MAPPING.md)。