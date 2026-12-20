"""Inspect rendered Typst thesis pages. Requires PyMuPDF."""
import argparse
import re
from pathlib import Path
from statistics import median

import fitz

ROOT = Path(__file__).resolve().parents[1]
CM = 72 / 2.54


def compact(text):
    return "".join(text.split())


def spans(page):
    return [s for b in page.get_text("dict", flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)["blocks"]
            for line in b.get("lines", []) for s in line["spans"] if s["text"].strip()]


def roman(n):
    text = ""
    for value, token in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
                         (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
                         (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        count, n = divmod(n, value)
        text += token * count
    return text


def baselines(row, size):
    return sorted({round(s["origin"][1], 2) for s in row if abs(s["size"] - size) < .05})


def check_fixed_pages(pages, contents, starts, facts, issues):
    title = baselines(pages[0], 26)
    if not 1 <= len(title) <= 2:
        issues.append("未识别一至两行 26 pt 中文题名")
    else:
        chars = sum(len(compact(s["text"])) for s in pages[0] if abs(s["size"] - 26) < .05)
        facts.append(f"中文题名 {chars} 字符，{len(title)} 行，首行基线 {title[0]:.1f} pt")
        if chars > 25:
            issues.append("中文题名超过 25 字符")
        if min(abs(title[0]-v) for v in (203, 196.2)) > 1:
            issues.append("中文题名位置与 202605 样张不符")
    front = contents[:starts["摘要"]]
    en = next((i for i, t in enumerate(front) if "submittedtoTsinghuaUniversity" in t), None)
    if en is None or not baselines(pages[en], 20):
        issues.append("未识别英文封面或 20 pt 英文题名")
    else:
        title = baselines(pages[en], 20)
        facts.append(f"英文题名 {len(title)} 行，首行基线 {title[0]:.1f} pt")
        if abs(title[0]-179) > 1 or any(abs(b-a-31.1) > .3 for a,b in zip(title, title[1:])):
            issues.append("英文题名起始位置或行距与样张不符")
    authorization = next((i for i, t in enumerate(front) if "关于学位论文使用授权" in t), None)
    if authorization is not None:
        t = front[authorization]
        if "其中包括但不限于" not in t or "报送相应的学位论文" not in t:
            issues.append("授权书措辞与 202605 博硕通用授权书不同")
        ys = baselines(pages[authorization], 14)
        if len(ys) < 3 or any(abs(b-a-26) > .3 for a,b in zip(ys, ys[1:])):
            issues.append("授权正文应为 14 pt 字、26 pt 行距")
        else:
            facts.append("授权正文 14 pt，行距 26 pt")
        if "作者签名" not in t or "导师签名" not in t:
            issues.append("授权书签名栏缺失或跨页")
    if "声明" in starts:
        secret = "★" in contents[0]
        public_clause = "不包含涉及国家秘密的内容" in contents[starts["声明"]]
        if secret == public_clause:
            issues.append("请检查封面的密级标记与公开或涉密声明是否一致")


def check_captions_and_citations(doc, pages, first, end, facts, issues):
    figures, tables, citations = 0, 0, 0
    for i in range(first, end):
        row = pages[i]
        for m in re.finditer(r"\[(\d+(?:[-–,]\d+)*)\]", compact(doc[i].get_text())):
            citations += 1
            parts = re.split(r"[-–,]", m[1])
            for a, b, sep in zip(parts, parts[1:], re.findall(r"[-–,]", m[1])):
                if sep == "," and int(b) == int(a) + 1:
                    issues.append(f"第 {i+1} 页有未压缩的连续序号 {m[0]}，请确认是否为引文")
        lines = {}
        for span in row:
            y = round(span["origin"][1], 1)
            lines.setdefault(y, []).append(span)
        for y, line in lines.items():
            text = compact("".join(s["text"] for s in line))
            label = re.match(r"^(续?表|图)\d+[.-]\d+", text)
            if not label or abs(line[0]["size"] - 11) > .1:
                continue
            if label[1] == "图":
                figures += 1
                # Only a standalone image directly above the caption has a measurable gap.
                bottoms = [image["bbox"][3] for image in doc[i].get_image_info() if image["bbox"][3] < y]
                if bottoms and not any(max(bottoms) < n < y for n in lines):
                    gap = y - 11*.8 - max(bottoms)
                    if abs(gap-6) > .5:
                        issues.append(f"第 {i+1} 页单图与图题间距约 {gap:.1f} pt，应为 6 pt")
            else:
                tables += 1
                rules = [d["rect"].y0 for d in doc[i].get_drawings()
                         if d["rect"].y0 > y and d["rect"].height < 1 and d["rect"].width > 20]
                if rules and not any(y < n < min(rules) for n in lines):
                    if abs(min(rules)-y-2.2-6) > .5:
                        issues.append(f"第 {i+1} 页表题与顶线间距偏离 6 pt")
    facts.append(f"正文识别 {figures} 个图题、{tables} 个表题（含续表）、{citations} 处方括号数字序号")


def inspect(doc, printing=False):
    issues, facts = [], []
    pages = [spans(page) for page in doc]
    height = doc[0].rect.height
    contents = [compact("".join(s["text"] for s in row if 80 < s["origin"][1] < height - 75))
                for row in pages]
    headings = [(compact(title), number - 1) for level, title, number in doc.get_toc() if level == 1]
    starts = dict(headings)
    for i, page in enumerate(doc):
        if abs(page.rect.width - 21 * CM) > 1 or abs(page.rect.height - 29.7 * CM) > 1:
            issues.append(f"第 {i+1} 页不是 A4")
    facts.append(f"检查 {len(pages)} 页，按 PDF 物理页定位")
    if not {"摘要", "Abstract"} <= starts.keys():
        return facts, issues + ["未定位中英文摘要书签，请检查是否为本模板生成的完整 PDF"]
    check_fixed_pages(pages, contents, starts, facts, issues)
    zh, en = starts["摘要"], starts["Abstract"]
    toc = next((i for i in range(en + 1, len(pages)) if contents[i].startswith("目录")), None)
    if toc is None:
        issues.append("未找到目录")
    if not zh < en:
        issues.append("中英文摘要顺序有误")
    zh_count = None
    for heading, first, end, delimiter in (("摘要", zh, en, "关键词"), ("Abstract", en, toc, "Keywords")):
        if end is None:
            continue
        text = "".join(contents[first:end]).removeprefix(heading)
        body, sep, words = text.rpartition(delimiter)
        if not sep:
            issues.append(f"{heading} 缺少关键词")
            continue
        count = len([v for v in re.split("[;；]", words.lstrip("：:")) if v])
        facts.append(f"{heading}占 {end-first} 页，关键词 {count} 个")
        if not 1 <= count <= 5:
            issues.append(f"{heading}关键词数量应为 1–5 个")
        if heading == "摘要":
            zh_count = count
            facts.append(f"中文摘要约 {len(body)} 字符（含标点，去除空白）")
            if not 800 <= len(body) <= 1000:
                issues.append("中文摘要应为 800–1000 字符")
            if end - first != 1:
                issues.append("中文摘要超过一页")
        elif zh_count is not None and count != zh_count:
            issues.append("中英文关键词数量不一致")
    for name in ("致谢", "声明"):
        if name in starts:
            first = starts[name]
            end = next((i for _, i in headings if i > first), len(doc))
            used = sum(bool(x) for x in contents[first:end])
            facts.append(f"{name}占 {used} 页")
            if used != 1:
                issues.append(f"{name}应单独一页")
    committee = next((i for i, v in enumerate(contents[:zh]) if "答辩委员会名单" in v), None)
    if committee is not None:
        end = next((i for i in range(committee+1, zh) if "使用授权" in contents[i]), zh)
        used = sum(bool(v) for v in contents[committee:end])
        facts.append(f"委员会名单占 {used} 页")
        if used != 1:
            issues.append("委员会名单超过一页，请核对拆页标题")
    body = next((i for i, v in enumerate(contents) if v.startswith("第1章")), None)
    if body is None:
        return facts, issues + ["未定位正文第 1 章"]
    if printing:
        for i in range(1, zh, 2):
            if pages[i]:
                issues.append(f"第 {i+1} 页应为单面材料的空白背页")
        if zh % 2 or body % 2:
            issues.append("打印版中文摘要和正文均应从右页开始")
    for i, row in enumerate(pages[zh:], zh):
        if not row:
            continue
        if any(s["origin"][1] > height or s["origin"][1] < 0 or
               s["bbox"][0] < -1 or s["bbox"][2] > doc[i].rect.width+1 for s in row):
            issues.append(f"第 {i+1} 页文字超出纸张范围")
        expected = roman(i - zh + 1) if i < body else str(i - body + 1)
        foot = [s for s in row if s["origin"][1] > height - 75]
        head = [s for s in row if s["origin"][1] < 80]
        if not foot or compact(foot[-1]["text"]) != expected:
            issues.append(f"第 {i+1} 页页码应为 {expected}")
        elif abs(height - foot[-1]["origin"][1] - 2.2*CM) > 2:
            issues.append(f"第 {i+1} 页页脚距边界偏离 2.2 cm")
        if not head or abs(head[0]["bbox"][1] - 2.2*CM) > 3:
            issues.append(f"第 {i+1} 页篇眉缺失或距边界偏离 2.2 cm")
    rule = next((d["rect"] for d in doc[zh].get_drawings() if d["rect"].width > 14*CM), None)
    if rule is None or max(abs(rule.x0 - 3*CM), abs(rule.x1 - 18*CM)) > 1:
        issues.append("摘要页篇眉横线未落在左右 3 cm 边界")
    else:
        facts.append("摘要页左右边距 3 cm（按篇眉横线测量）")
    refs = starts.get("参考文献", len(doc))
    check_captions_and_citations(doc, pages, body, refs, facts, issues)
    fonts = set()
    gaps = []
    for row in pages[body:refs]:
        lines = set()
        for s in row:
            if 84 < s["origin"][1] < height-84 and len(compact(s["text"])) >= 5 and abs(s["size"]-12) < .1:
                lines.add(round(s["origin"][1], 1))
                fonts.add(s["font"])
        ys = sorted(lines)
        gaps.extend(b-a for a, b in zip(ys, ys[1:]) if 14 < b-a < 25)
    facts.append("12 pt 正文样本字体为 " + "、".join(sorted(fonts)))
    if not any("SimSun" in f for f in fonts):
        issues.append("正文样本未检测到中易宋体，请核对字体或样本长度")
    if gaps:
        facts.append(f"正文相邻基线间距中位数 {median(gaps):.1f} pt")
        if abs(median(gaps) - 20) > .3:
            issues.append("正文样本行距偏离 20 pt")
    else:
        issues.append("正文样本不足，无法测量行距")
    if refs < len(doc):
        row = pages[refs]
        num = next((i for i,s in enumerate(row) if compact(s["text"]) == "[1]"), None)
        if num is not None and num + 1 < len(row):
            indent = row[num+1]["origin"][0] - row[num]["origin"][0]
            facts.append(f"首条文献悬挂缩进 {indent:.2f} pt")
            if min(abs(indent-CM), abs(indent-21)) > .3:
                issues.append("首条文献悬挂缩进应为 1 cm 或两个五号汉字符")
    return facts, issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", nargs="?", type=Path, default=ROOT / "main.pdf")
    parser.add_argument("--print", dest="printing", action="store_true", help="检查打印版空白背页和右页起始")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    with fitz.open(args.pdf) as doc:
        facts, issues = inspect(doc, args.printing)
    lines = [f"# {args.pdf.name} 排版抽查", "", *("- " + s for s in facts),
             "", "## 需核对", "", *("- " + s for s in (issues or ["抽查项目未发现问题"]))]
    result = "\n".join(lines) + "\n"
    print(result)
    if args.report:
        if args.report.suffix.lower() != ".md" or args.report.resolve() == args.pdf.resolve():
            parser.error("报告须另存为 .md 文件")
        args.report.write_text(result, encoding="utf-8")
    return int(args.strict and bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
