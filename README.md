# 清华大学研究生学位论文 Typst 模板

**v1.1.0** · [版本记录](CHANGELOG.md) · [快速入门](guide.md) · [使用手册](MANUAL.md) · [排版对照](MAPPING.md) · [LaTeX 转换](tools/CONVERSION.md)

面向清华大学博士、硕士研究生的非官方模板，按 2026 年 5 月版《研究生学位论文写作指南》及配套样张校准。用 Typst 撰写论文，同一份源文件也可生成 ThuThesis 工程。

## 开始写作

1. 安装 Typst（验证版本 0.15.1）。默认排版使用宋体、黑体、仿宋、楷体、Arial、Times New Roman、Cambria Math 和 Consolas。首次编译需联网获取所用 Typst 包。
2. 编辑 [metadata.typ](metadata.typ) 中的论文信息、学位、导师、名单与输出设置。中英文摘要在 [matter/abstract.typ](matter/abstract.typ)。
3. 在 [chapters/](chapters/) 中写正文，到 [main.typ](main.typ) 组织章节。请用自己的章节和材料替换示例。

在仓库根目录编译。未安装 RTK 时，将命令开头的 `rtk proxy` 或 `rtk` 去掉即可。

```powershell
rtk typst compile main.typ main.pdf
```

## 生成、检查和转换

需要 Python 工具时使用 Python 3.11 或更高版本。PDF 检查、章节导出及 Excel 转换的依赖可用 `rtk proxy python -m pip install -r tools/requirements.txt` 安装。

| 任务 | 根目录命令 | 结果 |
|---|---|---|
| 生成电子版并分章导出 | `rtk proxy python tools/thesis.py --chapters all` | `output/thesis.pdf`、分章 PDF 和 `audit.md` |
| 检查双面打印稿 | `rtk proxy python tools/thesis.py --print --submit --out output/print` | 打印版 PDF 和检查报告 |
| 抽查已有 PDF | `rtk proxy python tools/check_format.py main.pdf --strict` | 终端版面报告 |
| 生成 LaTeX 源码 | `rtk proxy python tools/convert.py --no-compile` | `tools/latex-thesis/main-typst.tex` |
| 生成并编译 LaTeX | `rtk proxy python tools/convert.py --strict` | 同目录 PDF 和 `tools/conversion-report.md` |

LaTeX 编译需要 XeLaTeX、BibTeX 和相应宏包，建议使用完整 TeX Live。转换器支持[手册列出的语法](tools/CONVERSION.md)，两端允许自然换行及分页差异。

`--submit` 会报告模板中的作者与简历占位内容。正式提交前请核对作者信息、院系要求和签字页。盲审时请单独检查 PDF 中的图片、引用、个人信息及文档属性，避免发送整个工作目录。

## 文件与示例

| 位置 | 用途 |
|---|---|
| [chapters/intro.typ](chapters/intro.typ) | 基本语法、插图、表注及文献引用 |
| [chapters/chapter1.typ](chapters/chapter1.typ) | 多行公式、子公式、组合图及引用 |
| [chapters/research.typ](chapters/research.typ) | 按章编号、公式引用、命题、算法、多级表头和 CSV |
| [chapters/workbench.typ](chapters/workbench.typ) | 可选示例，包含工作簿、不规则子图、横向长表及修订 |
| [matter/](matter/) | 前后置材料与 [符号库](matter/terms.json) |
| [data/](data/)、[images/](images/)、[ref.bib](ref.bib) | 数据表、插图和文献 |
| [thu-thesis.typ](thu-thesis.typ)、[src/](src/) | 模板入口、排版规则和组件 |
| [tools/](tools/) | 构建、检查、转换、测试及 ThuThesis 快照 |

## 开发与测试

```powershell
rtk proxy python -m pip install -r tools/requirements-dev.txt
rtk proxy python -m pytest tools/tests -q
```

版本号统一读取 [src/VERSION](src/VERSION)。可用 `rtk proxy python tools/convert.py --version` 查询。发布时请保留模板、工具和示例目录结构。

## 许可证

[TnTT](https://github.com/tuna/thuthesis-typst/tree/84e7803334e22bfc8bb5192392ebe148e6d9a7d8) 提供双语文献组件，原始版权声明见 [MIT 许可](src/LICENSE-TnTT)。研究生页面的取舍见 [MAPPING.md](MAPPING.md)。随转换器提供的 [ThuThesis v7.7.1](https://github.com/tuna/thuthesis/tree/v7.7.1) 快照保留其 LPPL 许可。其余模板代码沿用本项目 MIT 许可。