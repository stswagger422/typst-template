# 清华大学 Typst 学位论文模板 使用说明

## 1. 项目结构
本模板基于 `uo-Tsinghua-Thesis-Typst-Template` 进行了模块化改进，并适配了 202503 版《研究生学位论文写作指南》。主要文件/目录：

- `main.typ`: 主入口文件，负责组织章节和参考文献。
- `thu-thesis.typ`: 模板核心逻辑，包含样式、字体与辅助函数（如 `tupian`、`biaoge`）。
- `metadata.typ`: 核心配置文件，包含 `settings`（论文信息）与 `other_contents`（摘要、致谢等）。
- `chapters/`: 存放各章节正文。
- `ref.bib`: 参考文献库。

## 2. 快速开始
1. 配置信息与摘要：打开 `metadata.typ`，在 `settings` 中填入论文题目、作者等信息，在 `other_contents` 中编写摘要、致谢等。
2. 编写正文：在 `chapters/` 目录下创建 `.typ` 文件。推荐使用新的章节结构：在章节文件中以 `#let main = [ ... ]` 定义该章内容，然后在 `main.typ` 中导入并调用。

示例：在章节文件（`chapters/intro.typ`）中：

```typst
#let main = [
  = 章节标题
  正文内容...
]
```

在 `main.typ` 中导入并调用：

```typst
#import "chapters/intro.typ": main as intro

#intro
```

采用此模式可以把章节内容作为值导出，便于在 `main.typ` 中按需重排或组合章节。

## 3. 单章预览模式
编写单章内容时，可启用单章预览以快速查看效果，避免编译整个论文花费时间。模板支持两种常见预览方式：

### 方式 A — 在章节文件中直接预览（推荐调试时使用）
1. 在章节文件顶部添加或确保存在 `#show` 规则，例如：

```typst
#show: doc => chapter_conf(settings, doc: doc)
#bibliography("../ref.bib", style: settings.参考文献格式)
```

2. 保存并直接编译该章节文件（多数编辑器会编译当前打开文件），即可查看单章效果（包含章节样式、图表编号与参考文献）。
3. 完成章节编辑后，建议注释或移除上述 `#show`/`#bibliography` 行，以防与 `main.typ` 的整体编译重复处理。

### 方式 B — 在 `main.typ` 中导入并单独渲染某章
1. 在 `main.typ` 中按示例导入：

```typst
#import "chapters/intro.typ": main as intro
#intro
```

2. 编译 `main.typ`（若 `main.typ` 中仅包含该章的导入与调用），即可输出该章内容，便于查看合并后效果（例如页码、样式一致性）。

两种方式各有优劣：方式 A 更便于章节内快速调试与预览；方式 B 更接近最终合并后的渲染。

## 4. 核心功能与规范
- 202503 指南适配：默认页边距（上 3.5cm，下/左/右 2.5cm）和固定 20pt 行间距。
- 字体切换：在 `metadata.typ` 中可一键切换 Windows 字体（宋体/黑体）或开源字体。
- 图表自动编号：按章编号（如 图 1.1），自动处理中文标签。
- 三线表支持：使用 `#biaoge()` 便捷生成符合规范的三线表，支持跨页自动生成“续表”题。
- 图片插入：使用 `#tupian()` 插入图片，支持图注并避免图题跨页。
- 公式编号：公式按章编号（如 式 (1.1)）。

## 5. 维护与更新
- 样式修改：在 `thu-thesis.typ` 中调整 `set` 和 `show` 规则。
- 内容修改：大多数用户仅需更改 `metadata.typ` 与 `chapters/` 中的内容。

---

如果需要，我可以：
- 把 `guide.md` 加入到 Git 并推送到你已配置的远端仓库；
- 或生成一个更精简的 README 版本并加入项目根目录。