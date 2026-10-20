# thuthesis 模板快照

这里存放转换器使用的 thuthesis 模板快照，使仓库自包含，不依赖本机下载路径。

## 当前版本

- `thuthesis-v7.7.1/`：thuthesis 7.7.1（2026/05/26）
- 来源：<https://github.com/tuna/thuthesis>
- 许可证：LaTeX Project Public License 1.3c，见 `thuthesis-v7.7.1/LICENSE`

## 保留的文件

- 编译所需：`thuthesis.cls`、`thuthesis-*.bst/.bbx/.cbx`、
  `thu-fig-logo.pdf`、`thu-text-logo.pdf`、`thusetup.tex`
- 源文件与说明：`thuthesis.dtx`、`thuthesis.ins`、`README.md`、`CHANGELOG.md`、`LICENSE`

示例论文内容（`data/`、`figures/`、`ref/`）、示例 PDF 和文档 PDF 没有放入，
转换器不需要它们。

## 升级模板

1. 把新版本解压到 `tools/template/thuthesis-<version>/`；
2. 修改 `tools/convert.toml` 的 `template_source` 指向新目录；
3. `python tools/convert.py --check-template` 检查兼容性和同步状态；
4. `python tools/convert.py` 自动同步 `tools/latex-thesis/`。

`tools/latex-thesis/thusetup.tex` 是用户维护的文件，同步不会覆盖；如果新模板的
`thusetup.tex` 有变化，报告会提示手动合并。
