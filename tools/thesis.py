"""Build the complete thesis, inspect rendered pages and export chapters."""
import argparse
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

import fitz

from check_format import CM, inspect, compact, spans
from typ2thu.bib import find_entry_spans, get_field
from typ2thu.errors import Diagnostics
from typ2thu.typst_parser import parse_metadata
from typ2thu.emit_meta import value_plain, is_blind


def load_terms(root, events, issues):
    seen = {}

    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                issues.append("符号库重复键 " + k)
            obj[k] = v
        return obj

    terms = json.loads((root/"matter/terms.json").read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    used = {(e["kind"], e["key"]) for e in events}
    for key, item in terms["symbols"].items():
        mark = item["symbol"]
        if mark in seen:
            issues.append(f"同一符号 {mark} 重复定义：{seen[mark]}、{key}，请核对含义和单位")
        seen[mark] = key
    return [key for group, kind in (("symbols", "symbol"), ("abbreviations", "abbr"))
            for key in terms[group] if (kind, key) not in used]


def check_bib(path, issues):
    text = path.read_text(encoding="utf-8-sig")
    dois, keys = {}, set()
    for start, end, key in find_entry_spans(text):
        entry = text[start:end]
        kind = re.match(r"@(\w+)", entry)[1].lower()
        body = re.split(r"[({]", entry, maxsplit=1)[1][:-1]
        if key in keys:
            issues.append("重复文献键 " + key)
        keys.add(key)
        groups = ["title", "author/editor/organization", "year/date"]
        if kind == "article":
            groups += ["journal/journaltitle"]
        if kind in ("book", "inbook"):
            groups += ["publisher"]
        if kind in ("phdthesis", "mastersthesis", "thesis", "report", "techreport"):
            groups += ["school/institution/publisher"]
        if kind in ("online", "www"):
            groups += ["url", "urldate"]
        if kind == "inproceedings":
            groups += ["booktitle"]
        if kind == "patent":
            groups += ["number"]
        missing = [g for g in groups if not any(get_field(body, k) for k in g.split("/"))]
        if missing:
            issues.append(f"文献 {key} 请核对字段 " + "、".join(missing))
        doi = (get_field(body, "doi") or "").strip().lower()
        doi = re.sub(r"^(https?://(dx\.)?doi.org/|doi:\s*)", "", doi)
        if doi:
            if doi in dois:
                issues.append(f"重复 DOI：{dois[doi]}、{key}")
            dois[doi] = key


def check_links(events, issues):
    labels = collections.Counter(e["key"] for e in events if e["kind"] == "label")
    for key, count in labels.items():
        if count > 1:
            issues.append("重复标签 " + key)
    refs = {}
    for e in events:
        if e["kind"] == "ref":
            refs.setdefault(e["key"], []).append((e["page"], e["y"]))
    for e in events:
        if e["kind"] not in ("figure","table"):
            continue
        key, page = e["key"], e["page"]
        title = "图" if e["kind"] == "figure" else "表"
        if not key:
            issues.append(f"第 {page} 页{title}未设置标签")
        elif key not in refs:
            issues.append(f"第 {page} 页{title} {key} 未引用")
        elif min(refs[key]) > (page, e["y"]+1):
            issues.append(f"第 {page} 页{title} {key} 的首次引用在图表之后")


def check_pages(doc, events, issues, settings, dpi):
    private = []
    if is_blind(settings):
        for field in ("作者名","作者_英","导师","导师_英","副导师","副导师_英","联合导师","联合导师_英"):
            value = value_plain(settings.get(field)).strip()
            if value:
                name = re.split(r"[\s,，]", value)[0] if "导师" in field and "英" not in field else value
                if len(name) >= 2:
                    private.append((field, compact(name).casefold()))
    checked = set()
    texts = []
    for page in doc:
        i = page.number+1
        text = page.get_text()
        h, w = page.rect.height, page.rect.width
        runs = spans(page)
        main = " ".join(s["text"] for s in runs if 80 < s["origin"][1] < h-75)
        texts.append(main)
        for field, name in private:
            if name in compact(text).casefold():
                issues.append(f"第 {i} 页疑似残留{field}信息")
        if re.search(r"\b(?:todo|fixme|xxx+|tbd)\b|待填写|待补充|某某|20XX|占位符", text, re.I):
            issues.append(f"第 {i} 页含待办或占位内容")
        if re.search(r"[一-龥][,;!?]|[，。；！？][,;!?]", main):
            issues.append(f"第 {i} 页可能混用中英文标点")
        if re.search(r"\d(?:mm|cm|kg|Hz|kHz|MPa|rpm|r/min|ms|μm|m/s|N/m)(?![a-zA-Z])", main):
            issues.append(f"第 {i} 页可能缺少数值与单位间距")
        for img in page.get_image_info():
            rect = fitz.Rect(img["bbox"])
            if rect.width <= 0 or rect.height <= 0:
                continue
            if min(rect.x0,rect.y0,w-rect.x1,h-rect.y1) < 3*CM-1:
                issues.append(f"第 {i} 页位图可能超出版心")
            actual = min(img["width"]/rect.width, img["height"]/rect.height)*72
            if actual < dpi:
                issues.append(f"第 {i} 页位图约 {actual:.0f} dpi，低于设定的 {dpi} dpi")
        for xref, _, kind, name, *_ in page.get_fonts(full=True):
            if xref not in checked and kind != "Type3":
                checked.add(xref)
                if not xref or not doc.extract_font(xref)[-1]:
                    issues.append(f"字体 {name} 可能未嵌入")
        for e in events:
            if e["page"] == i and e["kind"] == "heading" and e["y"] > h-150:
                if not any(e["y"]+30 < s["origin"][1] < h-75 for s in runs):
                    issues.append(f"第 {i} 页末疑似孤立标题")
    for field, name in private:
        if name in compact(str(doc.metadata)+str(doc.get_toc())).casefold():
            issues.append("PDF 元数据或书签疑似残留" + field)
    return texts


def count_words(text):
    return len(re.findall(r"[一-龥]|[A-Za-z]+(?:-[a-z]+)*|\d+(?:\.\d+)?", text))


def statistics(doc, events, texts, selected, folder):
    parts = [e for e in events if e["kind"] in ("chapter","part","appendix")]
    chapters = [e for e in parts if e["kind"] == "chapter"]
    if selected != "all" and selected:
        selected = {int(x) for x in selected.split(",")}
        if not selected <= set(range(1,len(chapters)+1)):
            raise ValueError("章节编号超出范围")
    lines = ["## 正文统计", "", "| 章节 | PDF 页 | 估算字数 | 图 | 表 | 公式 | 引用文献种数 |",
             "|---|---|---:|---:|---:|---:|---:|"]
    total = collections.Counter()
    all_cites = set()
    for number, chapter in enumerate(chapters, 1):
        start = chapter["page"]
        end = min((e["page"]-1 for e in parts if e["page"] > start), default=len(doc))
        events_here = [e for e in events if start <= e["page"] <= end]
        counts = collections.Counter(e["kind"] for e in events_here)
        cites = {e["key"] for e in events_here if e["kind"] == "cite"}
        all_cites |= cites
        counts["words"] = count_words(" ".join(texts[start-1:end]))
        total.update(counts)
        lines.append(f"| 第 {number} 章 | {start}–{end} | {counts['words']} | {counts['figure']} | "
                     f"{counts['table']} | {counts['equation']} | {len(cites)} |")
        if selected == "all" or selected and number in selected:
            with fitz.open() as out:
                out.insert_pdf(doc, from_page=start-1, to_page=end-1)
                out.set_toc([[level,title,p-start+1] for level,title,p in doc.get_toc() if start <= p <= end])
                out.save(folder/f"chapter-{number:02d}.pdf", garbage=4, deflate=True)
    lines.append(f"| 合计 | | {total['words']} | {total['figure']} | {total['table']} | "
                 f"{total['equation']} | {len(all_cites)} |")
    lines.extend(["", "字数按汉字、英文单词、数字串估算，含图题和表格。页码是 PDF 物理页。", "",
                  f"附录 {sum(e['kind']=='appendix' for e in events)} 个。"])
    return lines


def main():
    from typ2thu import __version__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out", type=Path, default=Path("output"))
    parser.add_argument("--chapters", help="all 或 1,3")
    parser.add_argument("--mode", choices=["定稿","草稿","修订"])
    parser.add_argument("--print", dest="printing", action="store_true", help="本次生成双面打印版并核对空白背页")
    parser.add_argument("--dpi", type=int, default=300)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--submit", action="store_true", help="编译定稿并启用严格检查")
    args = parser.parse_args()
    root = args.root.resolve()
    folder = root / args.out
    folder.mkdir(parents=True,exist_ok=True)
    settings,_ = parse_metadata((root/"metadata.typ").read_text(encoding="utf-8-sig"),"metadata.typ",Diagnostics())
    mode = "定稿" if args.submit else args.mode or value_plain(settings.get("写作模式")) or "定稿"
    if is_blind(settings) and mode != "定稿":
        parser.error("盲审导出请用 --mode 定稿，避免批注泄露身份")
    inputs = ["--input", "mode="+mode]
    if args.printing:
        inputs.extend(["--input", "output=打印"])
    pdf, report = folder/"thesis.pdf", folder/"audit.md"
    try:
        subprocess.run(["typst","compile",*inputs,"main.typ",str(pdf)],cwd=root,check=True)
        data = subprocess.check_output(["typst","eval","--in","main.typ",*inputs,"--input","audit=yes",
                                        "query(<thu-audit>).first().value"],cwd=root)
        events = json.loads(data)
        output_mode = value_plain(settings.get("输出模式"))
        printing = args.printing or output_mode == "打印" or (
            output_mode == "自动" and value_plain(settings.get("双面打印")) == "true")
        with fitz.open(pdf) as doc:
            facts, issues = inspect(doc, printing)
            if not is_blind(settings):
                required = ("学位层次", "学位类型", "学位名称", "英文学位名", "院系", "作者名", "作者_英", "导师", "导师_英")
                for name in required:
                    if not value_plain(settings.get(name)).strip():
                        issues.append(f"缺少封面字段 {name}")
                for zh, en in (("副导师", "副导师_英"), ("联合导师", "联合导师_英")):
                    if bool(value_plain(settings.get(zh))) != bool(value_plain(settings.get(en))):
                        issues.append(f"请同时填写 {zh} 和 {en}")
                if value_plain(settings.get("学位类型")) == "学术":
                    degree = value_plain(settings.get("学位层次"))
                    expected = {"博士": ("Doctor of Philosophy",), "硕士": ("Master of Arts", "Master of Science")}
                    if value_plain(settings.get("英文学位名")) not in expected.get(degree, ()):
                        issues.append("学术学位英文名称与学位层次不匹配")
                first_abstract = next((p for level, title, p in doc.get_toc()
                                       if level == 1 and compact(title) == "摘要"), 1)
                front = "".join(compact(doc[n].get_text()) for n in range(first_abstract-1))
                for phrase in ("公开评阅人和答辩委员会名单", "关于学位论文使用授权的说明"):
                    if phrase not in front:
                        issues.append(f"缺少前置材料：{phrase}")
                titles = {compact(title) for level, title, _ in doc.get_toc() if level == 1}
                for title in ("致谢", "声明", "个人简历、在学期间完成的相关学术成果", "答辩委员会决议书"):
                    if title not in titles:
                        issues.append(f"缺少后置材料：{title}")
                if not any(t.endswith("评语") for t in titles):
                    issues.append("缺少指导教师或小组评语")
            facts.append("已检查打印版空白背页和右页起始" if printing else "电子版不补单面材料的空白背页")
            unused = load_terms(root, events, issues)
            check_bib(root/value_plain(settings["文献库"]), issues)
            check_links(events, issues)
            texts = check_pages(doc, events, issues, settings, args.dpi)
            stats = statistics(doc, events, texts, args.chapters, folder)
        edits = [e for e in events if e["kind"] in ("TODO","新增","删除","替换")]
        todos = sum(e["kind"]=="TODO" for e in edits)
        if todos:
            issues.append(f"有 {todos} 项 TODO 未完成")
        issues = list(dict.fromkeys(issues))
        lines = ["# 论文检查报告", "", f"写作模式为{mode}。未完成 TODO {todos} 项。", "", *stats,
                 "", "未使用的符号与缩略语键名：" + ("、".join(unused) or "无"),
                 "", "## 需核对", "", *["- "+s for s in issues or ["未发现问题"]],
                 "", "## 版面抽查", "", *["- "+s for s in facts], "", "## 待办与修订", ""]
        for e in edits:
            detail = "" if is_blind(settings) else e["detail"]
            chapter = sum(c["kind"] == "chapter" and c["page"] <= e["page"] for c in events)
            lines.append(f"- 第 {chapter} 章，PDF 第 {e['page']} 页 {e['kind']} {detail}")
        report.write_text("\n".join(lines)+"\n",encoding="utf-8")
        print(f"{pdf}\n{report}\n需核对 {len(issues)} 项，TODO {todos} 项")
        return int(bool(issues) and (args.strict or args.submit))
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError) as error:
        print(f"构建或检查失败：{error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
