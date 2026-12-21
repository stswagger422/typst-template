# tools — Typst → thuthesis LaTeX 转换工具

把 `typst模板/` 里的论文**主体内容**转换成 thuthesis LaTeX，并用真实模板编译验证。

设计原则：

- **Typst 是唯一源文件**；LaTeX 每次全量重新生成，不手工修改生成物。
- **只转换内容与语义**：标题、段落、公式、图表、引用、算法、定理、前后置内容。
- **排版以 thuthesis 为准**：页边距、字体、行距、页眉页脚、封面、标题间距、
  图表编号等全部由 thuthesis 7.7.1 决定；Typst 模板的 `#set`/`#show` 不转换。
- 生成物只使用 thuthesis 已定义的命令/环境；模板没有的会写进报告，由你处理。

## 写作和提交检查

在根目录运行 `rtk proxy python tools/thesis.py --chapters all`，可得到完整 Typst PDF、分章 PDF 和检查报告。待办和修订请使用 `--mode 修订`；提交前用 `--submit` 生成定稿并检查未完成事项。完整参数见 [使用手册](../MANUAL.md#109-章节导出统计与提交检查)。

## 快速开始

在项目根目录运行：

```bash
python tools/convert.py                    # 同步模板 + 转换 + 编译 + 报告
python tools/convert.py --no-compile       # 只生成 .tex
python tools/convert.py --check-template   # 检查模板兼容性和同步状态
python tools/convert.py --check-typst      # 用 Typst 编译源文件
python tools/convert.py --no-sync          # 跳过模板同步
python tools/convert.py --strict           # 有警告也返回非零
```

转换结果在 `tools/latex-thesis/`，PDF 是 `tools/latex-thesis/main-typst.pdf`。
报告在 `tools/conversion-report.md`。

## 文件说明

| 文件 | 作用 |
|---|---|
| `convert.py` | 命令行入口 |
| `convert.toml` | 路径、输出目录、模板源 |
| `thuthesis_profile.toml` | 学位类型、字段映射、环境名 |
| `template/` | thuthesis 模板快照（LPPL 1.3c），仓库自包含 |
| `typ2thu/` | 解析器、数学翻译、LaTeX 生成、编译驱动 |
| `tests/` | 单元测试 + 真实 xelatex 端到端测试 |
| `latex-thesis/` | 生成的 LaTeX 项目（只保留 `thusetup.tex` 入库） |
| `conversion-report.md` | 生成的转换报告（不入库） |
| `CONVERSION.md` | 支持的 Typst 写法、算法/定理契约、模板升级流程 |

## 常用操作

### 改输出位置或模板源

编辑 `tools/convert.toml`：

```toml
[paths]
typst_root = ".."                 # Typst 论文根目录
thuthesis_root = "latex-thesis"   # → tools/latex-thesis/
template_source = "template/thuthesis-v7.7.1"
profile = "thuthesis_profile.toml"
```

相对路径以 `tools/convert.toml` 所在目录为基准。模板快照的说明见
`tools/template/README.md`。

### 更新 thuthesis 模板

1. 把新版本解压到 `tools/template/thuthesis-<version>/`；
2. 修改 `template_source` 指向新目录；
3. `python tools/convert.py --check-template` 看兼容性和同步状态；
4. `python tools/convert.py` 自动同步类/样式/logo 文件并编译。

`tools/latex-thesis/thusetup.tex` 是用户维护的宏包/宏定义文件，同步时**不会覆盖**。
如果模板源的 `thusetup.tex` 有变化，报告会提示你手动合并。

### 自定义宏包/宏

编辑 `tools/latex-thesis/thusetup.tex`。生成的 `thusetup-typst.tex` 会先
`\input{thusetup}`，再覆盖论文元信息，所以你的宏定义会保留。

### 加一种新的 Typst 写法

1. 在 `tools/typ2thu/typst_parser.py` 里解析成 AST；
2. 在 `tools/typ2thu/emit_latex.py` 里映射成 thuthesis 命令；
3. 在 `tools/tests/` 加 fixture/测试；
4. `python -m unittest discover tools/tests`。

如果映射用到了模板没有的命令，`--check-template` 会报出来；不要自己往
`thusetup.tex` 里加宏包，除非你确认要这么做。

## 写作约定

- 交叉引用直接写 `@fig:x`、`@tab:x`、`@eq:x`，**不要**再写“图/表/式”前缀；
  转换器会像 Typst 模板一样自动补。
- 图片用 PDF/PNG；SVG 会报错。
- `#set`/`#show` 会被忽略并给出警告；如果 `#show` 的替换结果属于正文内容，
  请直接写出替换后的文本。
- 算法用 `#algorithm(...)`，定理用 `#theorem[...]` 等，语法见 `CONVERSION.md`。

## 测试

```bash
python -m unittest discover tools/tests
```

端到端测试会从 `thuthesis-v7.7.1` 同步模板到临时目录，跑完整的
xelatex → bibtex → xelatex ×2。
