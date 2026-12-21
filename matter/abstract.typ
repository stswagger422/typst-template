// 示例摘要，仅用于演示一页内的段落、关键词与中英文对应关系。
#let 摘要 = [
  学位论文在撰写、评阅和归档过程中往往需要多次调整版式。对于含有大量公式、图表和交叉引用的工科论文，同一份研究成果还可能需要以不同的排版系统提交。若分别维护两套源文件，每次修改模型参数、替换实验数据或调整章节顺序，都需要逐项检查正文叙述与图表、公式编号之间的关系。为减少重复编辑，本文研究了如何从一份可直接编译的论文源文件生成两种排版结果，并利用成品文档检验格式要求的落实情况。

  本文以清华大学研究生学位论文为对象，将论文信息、正文内容与版式设置分开管理。作者在配置文件中填写学位类别、培养单位和指导教师等信息，在独立文件中撰写摘要、各章正文及附录。模板依据各部分的排列顺序生成封面和前后置页面，按照所在章节确定图、表和公式的编号。正文通过标签引用相应对象，章节次序改变后重新编译即可更新编号。为便于核对数值计算结果，模板直接读取外部数据文件，将列标题与数值按指定格式排入三线表，并在跨页时重复表头。

  在文档转换方面，本文选取标题、段落、数学表达式、图表和参考文献等常用结构，建立从 Typst 源码到 LaTeX 文档的转换规则。转换器先登记各章的标签，再解析正文中的引用关系，最后输出可独立编译的工程。对于无法转换的语句，转换器在报告中列出相应的源文件和位置。针对两种排版系统处理中文标点、数学字体与表格行距的差异，本文按照学校写作指南确定排版参数，并结合配套样张检查固定页面的布局。

  本文采用含有多级标题、组合图、长表和附录的示例文档进行验证。在两种输出中，连续公式均按章编号，自定义式号不占用自动序号，分图可单独引用，插图清单仅列出总图题。抽查还覆盖了页码在摘要和正文首页的切换，以及插入空白页后正文首页在印刷纸张上的位置。测量结果表明，示例中正文相邻行的基线距离为二十磅，参考文献条目内为十六磅。对于跨页表格，两种输出均能保留表头、续表编号和末页表注，但各页容纳的数据行数随排版系统而异。上述结果说明，分别核对内容对应关系和实际排版尺寸，有助于发现单凭编译状态无法识别的格式偏差。
]

#let 摘要_英 = [
  Engineering theses often contain many equations, tables, figures, and cross-references. Maintaining separate source files for two typesetting systems requires repeated checks whenever a model parameter, dataset, or chapter order changes. This study examines how a single editable source can produce two versions of a graduate thesis and how measurements of the resulting documents can reveal formatting errors.

  The template separates thesis metadata, chapter content, and layout rules. It generates the covers and front and back matter from the degree and supervision information. Figures, tables, and equations are numbered by chapter. References use labels so that recompilation updates the numbers after chapters are reordered. The template also reads external datasets into three-line tables and repeats the column headings on each continuation page.

  A converter maps common Typst structures to LaTeX. It registers labels, resolves cross-references, and generates a self-contained project. The conversion report identifies unsupported constructs and their source locations. Layout parameters follow the university’s “Graduate Thesis Writing Guide (202605)”. The accompanying examples provide reference positions for fixed pages.

  Tests used a sample thesis containing multilevel headings, composite figures, long tables, and appendices. Both outputs preserved the numbering sequence when custom equation tags were inserted. Individual panels could be referenced separately, while only the overall caption appeared in the list of figures. The checks also covered page numbering and the starting side of the first chapter in duplex printing. Measured baseline intervals were 20 points in body paragraphs and 16 points within bibliography entries. Both systems repeated table headings and retained the notes on the last page, although the number of rows per page differed. Checking content and layout separately revealed discrepancies that successful compilation alone could not detect.
]
