# 清华大学学位论文 Typst 模板

> 基于 Typst 的清华大学研究生学位论文模板，参照《研究生学位论文写作指南（202605）》。

## 特性

- 📄 **完整论文结构**：封面（中/英文）、摘要、目录、正文、参考文献、致谢、声明、附录等
- 🔤 **字体自适应**：一键切换 Windows 字体（宋体/黑体）与开源字体（Fandol），跨平台可用
- 🎨 **自动编号**：图表、公式、章节均按章自动编号（如图 1.1、式 (1.1)），附录自动切换为 A.1 格式
- 📊 **三线表**：内置 `#biaoge()` 函数，支持 Markdown 语法绘制三线表，跨页自动生成续表题
- 🖼️ **图片插入**：`#tupian()` 支持单图和[多行多列子图](chapters/chapter1.typ)，可自动编号、单独引用并转换为 LaTeX
- 📑 **章节目录**：可选显示章节级目录，适用于独立章文件编译
- ⚡ **编译快速**：Typst 引擎编译速度远快于 LaTeX，实时预览
- 🔗 **参考文献**：支持 GB/T 7714 国标格式，兼容 Zotero + Better BibTeX 导出的 BibLaTeX

## 一份源码生成两种 PDF

仅面向博士、硕士研究生。日常写作编译 `main.typ`，需要 LaTeX 时从同一份配置和正文生成 ThuThesis 工程。在项目根目录运行下列命令。

```powershell
rtk typst compile main.typ main.pdf
rtk proxy python tools/convert.py
```

第二条命令需要 XeLaTeX 和 BibTeX，生成 `tools/latex-thesis/main-typst.pdf`。只生成源码可加 `--no-compile`。支持的语法见[转换说明](tools/CONVERSION.md)。

- 修改 `metadata.typ` 中的学位层次、学位类型、中英文学位名、院系、作者、导师及名单。
- 纸质装订时设置 `输出模式: "打印"`，需要书脊时再启用 `生成书脊`。电子版默认不补空白背页。
- 启用 `盲审版本` 后两种输出都会隐藏封面姓名和个人材料。提交前核对正文、图片和附录，勿直接发送工作目录。

### 检查成品

安装 PyMuPDF 后运行 `rtk proxy python tools/check_format.py main.pdf --report format-report.md`。检查打印版时加 `--print`。随仓摘要为简短示例，正式稿应替换为 800–1000 字符。

[使用手册](MANUAL.md) 介绍子公式、公式清单、引用方式、附录独立文献、连续成果编号、不同评语和书脊配置。附录图表默认不进入正文清单。

## 快速开始

### 前置要求

- VS Code + [Tinymist](https://marketplace.visualstudio.com/items?itemName=myriad-dreamin.tinymist) 扩展
- Windows 系统需安装宋体/黑体等中文字体；Linux/macOS 可使用另行安装开源字体

### 使用方法

1. **配置论文信息**：编辑 `metadata.typ`，填写题目、作者、导师等。中英文摘要写在 `matter/abstract.typ`
2. **编写正文**：在 `chapters/` 下创建章节 `.typ` 文件
3. **编译输出**：在 VS Code 中打开 `main.typ`，按 `Ctrl+K V` 预览或右键选择"Typst: Show PDF"

### 文件结构

```
├── main.typ              # 主入口文件
├── thu-thesis.typ         # 模板核心库（样式、函数）
├── metadata.typ           # 用户配置
├── matter/                  # 摘要、符号表、附录与其他材料
├── src/                     # 字体、编号、页面和正文组件
├── ref.bib                # 参考文献库
├── chapters/
│   ├── _common.typ        # 章节公共导入
│   ├── intro.typ          # 示例教程章节
│   └── chapter1.typ       # 第一章示例
├── images/                # 图片资源
├── MAPPING.md             # 模板 ↔ 写作指南详细映射
├── MANUAL.md              # 详细使用手册
└── README.md              # 本文件
```

## 相关文档

- [使用手册 (MANUAL.md)](MANUAL.md) — 完整功能说明与示例
- [指南映射 (MAPPING.md)](MAPPING.md) — 模板字段与《写作指南》逐条对照
- [快速入门 (guide.md)](guide.md) — 简要使用说明

## 许可证

[TnTT](https://github.com/tuna/thuthesis-typst/tree/84e7803334e22bfc8bb5192392ebe148e6d9a7d8) 提供双语文献组件，原始版权声明见 [MIT 许可](src/LICENSE-TnTT)。研究生页面的取舍见 [MAPPING.md](MAPPING.md)。随转换器提供的 [ThuThesis v7.7.1](https://github.com/tuna/thuthesis/tree/v7.7.1) 快照保留其 LPPL 许可。其余模板代码沿用本项目 MIT 许可。