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
  - [11. 常见问题](#11-常见问题)
    - [Q: 编译报错 "font not found"](#q-编译报错-font-not-found)
    - [Q: 如何更改参考文献格式？](#q-如何更改参考文献格式)
    - [Q: 图表编号不连续或重置](#q-图表编号不连续或重置)
    - [Q: 目录页码不正确](#q-目录页码不正确)
    - [Q: 如何添加子图/子表？](#q-如何添加子图子表)
    - [Q: 如何导出为 Word 格式？](#q-如何导出为-word-格式)

---

## 1. 概述

本模板是基于 [Typst](https://typst.app/) 的清华大学研究生学位论文模板，严格遵循 **《研究生学位论文写作指南（202503）》** 编写。Typst 是一种新兴的标记式排版系统，相比 LaTeX 具有以下优势：

- **编译速度快**：秒级编译，无需等待
- **语法简洁**：类 Markdown 语法，学习成本低
- **实时预览**：配合 VS Code 扩展可边写边看
- **包管理**：内置包管理器，无需手动安装宏包

## 2. 环境准备

在 VS Code 中安装 [Tinymist](https://marketplace.visualstudio.com/items?itemName=nvarner.typst-lsp) 扩展，即可获得语法高亮、自动补全、实时预览等功能。

### 字体要求

本模板默认使用 Windows 系统字体（宋体、黑体、楷体、仿宋）。在 Linux/macOS 下可切换为开源字体（Fandol 系列）：

```typst
// 在 metadata.typ 中切换
字体: 开源字体,  // 改为 开源字体 而非 Win字体
```

## 3. 项目结构

```
.
├── main.typ                 # 主入口文件，组织全文
├── thu-thesis.typ           # 模板核心库（字体、样式、辅助函数）
├── metadata.typ             # 论文元信息与前言后记内容
├── ref.bib                  # 参考文献数据库 (BibLaTeX 格式)
├── guide.md                 # 快速入门指南
├── MAPPING.md               # 模板与写作指南详细映射表
├── README.md                # 项目介绍
├── MANUAL.md                # 本文件
├── chapters/
│   ├── _common.typ          # 章节公共导入模块
│   ├── intro.typ            # 示例教程章节
│   └── chapter1.typ         # 第一章示例
└── images/
    └── tupianhint.png       # 示例图片
```

## 4. 快速上手

### 编译整篇论文

在 VS Code 中打开 `main.typ`，按 `Ctrl+K V` 打开实时预览，或右键选择 **Typst: Show PDF**。

### 独立编译单个章节

打开 `chapters/` 下的章节 `.typ` 文件，同样按 `Ctrl+K V` 即可单独预览该章。

Tinymist 扩展会在保存文件时自动编译刷新，无需手动操作。

## 5. 配置论文信息

所有论文元信息均在 `metadata.typ` 中配置。

### 基本信息

```typst
#let settings = (
  字体: Win字体,              // 或 开源字体
  
  文章类型: "Thesis",         // "Thesis"(博/硕士) 或 "Dissertation"(本科)
  
  作者名: "某某某",
  作者_英: "Some Guy",
  
  论文题目: [论文题目],
  论文题目_书脊: "论文题目（不含换行）",  // 用于书脊
  论文题目_英: "English Title",
  
  副标题: "清华大学工学博士学位论文",
  院系: "计算机科学与技术系",
  英文学位名: "Doctor of Engineering",
  专业: "计算机科学与技术",
  专业_英: "Computer Science and Technology",
  
  导师: "某某某 教授",
  导师_英: "Professor Some Prof",
  副导师: none,                // 无副导师则设为 none
  副导师_英: none,
  
  日期: datetime.today(),      // 自动使用当前日期
)
```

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
盲审版本: false,             // 是否启用盲审封面
插图清单: true,              // 是否生成插图清单
附表清单: true,              // 是否生成附表清单
代码清单: false,             // 是否生成代码清单
右页起章: true,             // 章节是否从奇数页开始
```

### 摘要、致谢等前置后记内容

在 `metadata.typ` 的 `other_contents` 中填写：

```typst
#let 摘要 = [
  本文介绍了一种基于 Typst 的清华大学学位论文模板……
]

#let 致谢 = [
  感谢导师的悉心指导……
]

#let other_contents = (
  授权: 授权,
  摘要: 摘要,
  摘要_英: 摘要_英,
  附录: 附录,
  致谢: 致谢,
  声明: 声明,
  // ...
)
```

## 6. 编写正文

### 6.1 创建章节

在 `chapters/` 目录下创建 `.typ` 文件，使用以下模板：

```typst
// chapters/my_chapter.typ
#import "_common.typ":*
#show: doc => chapter_conf(settings, doc: doc)

#let main = [
  = 第一章标题

  正文内容……

  == 第一节

  小节内容……
]

#main
#bibliography("../ref.bib", style: settings.参考文献格式)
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
    | 列1      | 列2      | 列3      |
    | -------- | -------- | -------- |
    | 数据1    | 数据2    | 数据3    |
    | 数据4    | 数据5    | 数据6    |
  ],
  label: <表标签>,
)
```

三线表支持跨页自动生成"续表"题头，以及单元格合并（`^` 垂直合并、`<` 水平合并）。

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

// 多行公式
$ sum_(i=1)^n i = (n(n+1))/2 $
```

公式按章编号，格式为 `(1.1)`、`(1.2)`……附录中为 `(A.1)`。

### 6.6 引用

**引用图表、公式、章节：**

在被引用内容后添加标签，然后用 `@` 引用：

```typst
#tupian(caption: [实验结果], label: <实验结果>, ..)

// 引用处：
如 @实验结果 所示……
```

引用自动生成中文前缀："图 1.1"、"表 1.1"、"式 (1.1)"、"第 1 章"、"第 1.1 节"。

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

## 7. 章节目录

在独立编译章节时，可通过参数控制是否在正文前显示章节目录：

```typst
#show: doc => chapter_conf(settings, doc: doc, 显示章节目录: true)
```

启用后会在正文前自动生成"目　录"页面，且页码从正文重新开始计数。

## 8. 参考文献

参考文献在 `main.typ` 末尾统一生成：

```typst
#pagebreak()
#set text(lang: "en")
#bibliography(
  "ref.bib",
  title: "参考文献",
  style: settings.参考文献格式,
)
```

- 样式默认为 `gb-7714-2015-numeric`（GB/T 7714-2015 顺序编码制）
- 参考文献表为五号宋体，行距固定 16pt，悬挂缩进 2 字符
- 参考文献段前 3pt，段后 0pt

## 9. 定制样式

### 9.1 字体切换

```typst
// Windows 字体（默认）
字体: Win字体,

// 开源字体（Linux/macOS）
字体: 开源字体,
```

### 9.2 页边距调整

在 `thu-thesis.typ` 的 `conf` 函数中修改 `set page(margin: ...)`：

```typst
set page(margin: (top: 3cm, bottom: 3cm, left: 3cm, right: 3cm))
```

### 9.3 章节标题样式

在 `thu-thesis.typ` 的 `heading_style_handler` 函数中调整字号和间距：

```typst
// 一级标题：三号黑体居中，段前24pt，段后18pt
heading_helper(it, 字号.三号, above: 24pt, below: 18pt, …)

// 二级标题：四号黑体左对齐，段前24pt，段后6pt
heading_helper(it, 字号.四号, above: 24pt, below: 6pt, …)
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

### 10.3 整理论文

按章节文件组织正文，在 `main.typ` 中按顺序导入：

```typst
#import "chapters/intro.typ": main as intro
#intro

#import "chapters/chapter1.typ": main as chapter1
#chapter1

// 添加更多章节……
```

## 11. 常见问题

### Q: 编译报错 "font not found"

确保系统已安装所需中文字体，或在 `metadata.typ` 中切换为 `开源字体`。

### Q: 如何更改参考文献格式？

在 `metadata.typ` 中修改 `参考文献格式` 字段，支持 Typst 内置的多种格式，如 `"gb-7714-2015-numeric"`、`"apa"`、`"ieee"` 等。

### Q: 图表编号不连续或重置

模板已自动按章重置图表编号。如果手动使用了 `counter` 操作，需注意不要干扰自动计数。

### Q: 目录页码不正确

`chapter_conf` 中 `显示章节目录: true` 时，目录页不显示页码，正文从第 1 页重新开始。

### Q: 如何添加子图/子表？

Typst 原生不支持子图编号，可通过嵌套 `figure` 或 `grid` 排版实现：

```typst
#grid(
  columns: (1fr, 1fr),
  image("fig1.png", width: 80%),
  image("fig2.png", width: 80%),
)
```

### Q: 如何导出为 Word 格式？

Typst 目前不支持直接导出为 Word。可通过编译为 PDF 后另存为 Word，或使用 Pandoc 转换。

---

> 更多信息请参阅 [Typst 官方文档](https://typst.app/docs/) 和 [《研究生学位论文写作指南（202503）》](MAPPING.md)。