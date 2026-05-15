# 清华大学学位论文 Typst 模板

> 基于 Typst 的清华大学研究生学位论文模板，严格遵循《研究生学位论文写作指南（202503）》。

## 特性

- 📄 **完整论文结构**：封面（中/英文）、摘要、目录、正文、参考文献、致谢、声明、附录等
- 🔤 **字体自适应**：一键切换 Windows 字体（宋体/黑体）与开源字体（Fandol），跨平台可用
- 🎨 **自动编号**：图表、公式、章节均按章自动编号（如图 1.1、式 (1.1)），附录自动切换为 A.1 格式
- 📊 **三线表**：内置 `#biaoge()` 函数，支持 Markdown 语法绘制三线表，跨页自动生成续表题
- 🖼️ **图片插入**：`#tupian()` 函数便捷插图，图题与图注不会跨页分离
- 📑 **章节目录**：可选显示章节级目录，适用于独立章文件编译
- ⚡ **编译快速**：Typst 引擎编译速度远快于 LaTeX，实时预览
- 🔗 **参考文献**：支持 GB/T 7714 国标格式，兼容 Zotero + Better BibTeX 导出的 BibLaTeX

## 快速开始

### 前置要求

- VS Code + [Tinymist](https://marketplace.visualstudio.com/items?itemName=nvarner.typst-lsp) 扩展
- Windows 系统需安装宋体/黑体等中文字体；Linux/macOS 可使用内置开源字体

### 使用方法

1. **配置论文信息**：编辑 `metadata.typ`，填写题目、作者、导师、摘要等
2. **编写正文**：在 `chapters/` 下创建章节 `.typ` 文件
3. **编译输出**：在 VS Code 中打开 `main.typ`，按 `Ctrl+K V` 预览或右键选择"Typst: Show PDF"

### 文件结构

```
├── main.typ              # 主入口文件
├── thu-thesis.typ         # 模板核心库（样式、函数）
├── metadata.typ           # 论文元信息与前言后记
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

本项目基于 MIT 许可证开源。