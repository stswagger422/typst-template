// Typst 0.15 的 GB/T 数字样式从 publisher 读取学位授予单位和报告机构。
// 只在本次渲染的 BibTeX 副本中改字段名；显式 publisher 优先。
#let normalize-bib-fields(sources) = {
  let raw = str(sources)
  let entries = raw.matches(regex("(?im)^\\s*@(\\w+)\\s*[({]"))
  if entries.len() == 0 { return sources }
  let chunks = (raw.slice(0, entries.first().start),)
  for (index, entry) in entries.enumerate() {
    let end = if index + 1 < entries.len() { entries.at(index + 1).start } else { raw.len() }
    let chunk = raw.slice(entry.start, end)
    let kind = lower(entry.captures.first())
    if kind in ("phdthesis", "mastersthesis", "thesis", "report", "techreport") and not chunk.contains(regex("(?i),\\s*publisher\\s*=")) {
      let field = chunk.match(regex("(?i),\\s*(school|institution)\\s*="))
      if field != none {
        chunk = chunk.slice(0, field.start) + ", publisher = " + chunk.slice(field.end)
      }
    }
    if kind == "patent" {
      // CSL 不输出专利的 location。保留原号，优先采用显式国别。
      let number = chunk.match(regex("(?i),\\s*number\\s*=\\s*[{\"]([^{}\"]+)[}\"]"))
      if number != none {
        let id = number.captures.first().trim()
        let origin = chunk.match(regex("(?i),\\s*(?:location|address)\\s*=\\s*[{\"]([^{}\"]+)[}\"]"))
        let country = if origin != none { origin.captures.first().trim() }
          else if id.contains(regex("^CN\\s*[0-9]")) { "中国" } else { "" }
        if country != "" and not id.contains(regex("[,，]")) {
          chunk = chunk.slice(0, number.start) + ", number = {" + country + ", " + id + "}" + chunk.slice(number.end)
        }
      }
    }
    chunks.push(chunk)
  }
  bytes(chunks.join(""))
}

/// Bilingual bibliography
///
/// * Authors: csimide, OrangeX4
/// * Modified by: chillcicada
///
/// - sources (bytes): The bibliography sources, in BibTeX format or bytes
/// - title (content): The title of the bibliography page
/// - full (bool): Whether to show the unquoted bibliography entry
/// - style (str): The bibliography style, currently supports "gb-7714-2015-numeric"
/// - mapping (dictionary): The mapping table for replacing specific Chinese words/phrases with English translations. The keys are the Chinese words/phrases to be replaced, and the values are the corresponding English translations. This is used when style is "gb-7714-2015-numeric".
/// - extra-comma-before-et-al-trans (bool): Whether to add an extra comma before "et al. tran" when there are multiple translators. This is used when style is "gb-7714-2015-numeric".
/// - allow-comma-in-name (bool): Whether to allow commas in author names when determining the number of translators. If the CSL style used has commas in author names, please set this parameter to true. This is used when style is "gb-7714-2015-numeric".
/// -> content
#let bilingual-bibliography(
  sources,
  title: auto,
  full: true,
  style: "gb-7714-2015-numeric",
  mapping: (:),
  extra-comma-before-et-al-trans: false,
  allow-comma-in-name: false,
) = {
  // show heading.where(level: 1): set heading(bookmarked: true)

  if style == "gb-7714-2015-numeric" {
    sources = normalize-bib-fields(sources)
    // 从 BibTeX 的 “Family, Given” 记录恢复姓名的原始拼写。
    // 只处理作者区；同一姓氏存在不同拼写时保留 CSL 结果。
    let families = (:)
    for item in str(sources).matches(regex("(?i)\\bauthor\\s*=\\s*[{\"]([^{}\"]+)[}\"]")) {
      for author in item.captures.first().split(regex("(?i)\\s+and\\s+")) {
        let pair = author.split(",")
        if pair.len() < 2 { continue }
        let name = pair.first().trim()
        if not name.contains(regex("^[\\p{Latin}][\\p{Latin}’' -]+$")) { continue }
        let key = upper(name)
        families.insert(key, if families.at(key, default: name) == name { name } else { key })
      }
    }
    mapping = (
      (
        //"等": "et al",
        "卷": "Vol.",
        "册": "Bk.",
        // "译": ", tran",
        // "等译": "et al. tran",
        // 注: 请见下方译者数量判断部分。
      )
        + mapping
    )

    let to-string(content) = {
      if content.has("text") {
        content.text
      } else if content.has("children") {
        content.children.map(to-string).join("")
      } else if content.has("child") {
        to-string(content.child)
      } else if content.has("body") {
        to-string(content.body)
      } else if content == [ ] {
        " "
      }
    }

    show grid.cell.where(x: 1): it => {
      // 后续的操作是对 string 进行的。
      let ittext = to-string(it)
      // 判断是否为中文文献：去除特定词组后，仍有至少两个连续汉字。
      let pureittext = ittext.replace(regex("[等卷册和版本章期页篇译间者(不详)]"), "")
      if pureittext.find(regex("\p{sc=Hani}{2,}")) != none {
        // 新增功能：将带有“标准”两个字的一行中的 [Z] 替换为 [S]
        ittext = ittext.replace(regex("标准.*\[Z\]"), itt => {
          itt.text.replace(regex("\[Z\]"), "[S]")
        })
        ittext
      } else {
        // 若不是中文文献，进行替换
        // 第xxx卷、第xxx册的情况：变为 Vol. XXX 或 Bk. XXX。
        let reptext = ittext
        let stop = ittext.position(". ")
        if stop != none {
          let authors = ittext.slice(0, stop)
          authors = authors.replace(regex("(^|, )([\\p{Latin}’' -]+) ([A-Z]+)"), item => {
            let (prefix, family, initials) = item.captures
            prefix + families.at(family, default: family) + " " + initials
          })
          reptext = authors + ittext.slice(stop)
        }
        reptext = reptext.replace(regex("(第\s?)?\d+\s?[卷册]"), itt => {
          if itt.text.contains("卷") {
            "Vol. "
          } else {
            "Bk. "
          }
          itt.text.find(regex("\d+"))
        })

        // 第xxx版/第xxx本的情况：变为 1st ed 格式。
        reptext = reptext.replace(regex("(第\s?)?\d+\s?[版本]"), itt => {
          let num = itt.text.find(regex("\d+"))
          num
          if num.clusters().len() == 2 and num.clusters().first() == "1" {
            "th"
          } else {
            (
              "1": "st",
              "2": "nd",
              "3": "rd",
            ).at(num.clusters().last(), default: "th")
          }
          " ed"
        })

        // 译者数量判断：单数时需要用 trans，复数时需要用 tran 。
        /*
        注:
            1. 目前判断译者数量的方法非常草率：有逗号就是多个作者。但是在部分 GB/T 7714-2015 方言中，姓名中可以含有逗号。如果使用的 CSL 是姓名中含有逗号的版本，请将 bilingual-bibliography 的 allow-comma-in-name 参数设为 true。
            2. 在 GB/T 7714-2015 原文中有 `等译`（P15 10.1.3 小节 示例 1-[1] 等），但未给出相应的英文缩写翻译。CSL 社区库内的 GB/T 7714-2015 会使用 `等, 译` 和 `et al., tran` 的写法。为使中英文与标准原文写法一致，本小工具会译作 `et al. tran`。若需要添加逗号，请将 bilingual-bibliography 的 extra-comma-before-et-al-trans 参数设为 true。
            3. GB/T 7714-2015 P8 7.2 小节规定：“译”前需加逗号。因此单个作者的情形，“译” 会被替换为 ", trans"。与“等”并用时的情况请见上一条注。
            如果工作不正常，可以考虑换为简单关键词替换，即注释这段情况，取消 13 行 mapping 内 `译` 条目的注释。
        */
        reptext = reptext.replace(regex("\].+?译"), itt => {
          // 我想让上面这一行匹配变成非贪婪的，但加问号后没啥效果？
          let comma-in-itt = itt.text.replace(regex(",?\s?译"), "").matches(",")
          if (
            type(comma-in-itt) == array
              and comma-in-itt.len()
                >= (
                  if allow-comma-in-name { 2 } else { 1 }
                )
          ) {
            if extra-comma-before-et-al-trans {
              itt.text.replace(regex(",?\s?译"), ", tran")
            } else {
              itt.text.replace(regex(",?\s?译"), " tran")
            }
          } else {
            itt.text.replace(regex(",?\s?译"), ", trans")
          }
        })

        // `等` 特殊处理：`等`后方接内容也需要译作 `et al.`，如 `等译` 需要翻译为 `et al. trans`
        reptext = reptext.replace(regex("等."), itt => {
          "et al."
          // 如果原文就是 `等.`，则仅需简单替换，不需要额外处理
          // 如果原文 `等` 后没有跟随英文标点，则需要补充一个空格
          if not itt.text.last() in (".", ",", ";", ":", "[", "]", "/", "\\", "<", ">", "?", "(", ")", " ", "\"", "'") {
            " "
          }
          // 原文有英文句号时不需要重复句号，否则需要将匹配到的最后一个字符吐回来
          if not itt.text.last() == "." {
            itt.text.last()
          }
        })

        // 其他情况：直接替换
        reptext = reptext.replace(regex("\p{sc=Hani}+"), itt => {
          mapping.at(itt.text, default: itt.text)
          // 注意：若替换功能工作良好，应该不会出现 `default` 情形
        })
        reptext
      }
    }

    bibliography(bytes(sources), title: title, full: full, style: style)
  } else {
    bibliography(bytes(sources), title: title, full: full, style: style)
  }
}
