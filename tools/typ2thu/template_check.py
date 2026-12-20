"""扫描 thuthesis.cls / thusetup.tex，校验转换器要用的命令与环境是否存在。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class TemplateCapabilities:
    version: str = "unknown"
    commands: set[str] = field(default_factory=set)
    environments: set[str] = field(default_factory=set)
    packages: set[str] = field(default_factory=set)

    def has_command(self, name: str) -> bool:
        return name in self.commands or name in STANDARD_COMMANDS

    def has_env(self, name: str) -> bool:
        return name in self.environments or name in STANDARD_ENVS


STANDARD_COMMANDS = {
    "chapter", "section", "subsection", "subsubsection", "paragraph",
    "subparagraph", "textbf", "emph", "texttt", "textsuperscript",
    "textsubscript", "footnote", "label", "ref", "cite", "caption",
    "multicolumn", "clearpage", "tableofcontents", "listoffigures",
    "listoftables", "listoffiguresandtables", "maketitle", "bibliography", "url",
}
STANDARD_ENVS = {
    "figure", "table", "tabular", "itemize", "enumerate", "description",
    "equation", "aligned", "cases", "pmatrix", "bmatrix", "vmatrix",
    "verbatim", "center", "proof", "abstract", "abstract*",
}

# thuthesis 示例中直接使用的环境；class 内部可能通过宏生成，视为模板提供
CLASS_ENVS = {
    "committee", "comments", "resolution", "achievements", "abstract",
    "abstract*", "denotation", "resume", "acknowledgements",
}
CLASS_COMMANDS = {
    "statement", "copyrightpage", "maketitle", "thusetup", "tableofcontents",
    "listoffigures", "listoftables", "bibliography", "caption*",
}

PACKAGE_EXPORTS: dict[str, tuple[set[str], set[str]]] = {
    "algorithm": ({"caption"}, {"algorithm"}),
    "algorithmic": ({"STATE", "REQUIRE", "ENSURE", "WHILE", "ENDWHILE", "IF",
                     "ELSE", "ENDIF", "FOR", "ENDFOR", "RETURN", "COMMENT"},
                    {"algorithmic"}),
    "booktabs": ({"toprule", "midrule", "bottomrule"}, set()),
    "multirow": ({"multirow"}, set()),
    "threeparttable": ({"TPTnoteLabel", "TPTnoteSettings"},
                       {"threeparttable", "tablenotes"}),
    "subcaption": (set(), {"subfigure"}),
    "graphicx": ({"includegraphics"}, {"figure"}),
    "hyperref": ({"href", "url"}, set()),
    "natbib": ({"cite", "citep", "citet"}, set()),
    "amsmath": ({"text", "operatorname", "eqref"}, {"aligned", "cases", "pmatrix", "bmatrix"}),
    "amsthm": (set(), {"proof"}),
    "array": ({"newcolumntype"}, set()),
}


def strip_latex_comments(text: str) -> str:
    out: list[str] = []
    for line in text.splitlines():
        i = 0
        cut = len(line)
        while i < len(line):
            if line[i] == "%" and (i == 0 or line[i - 1] != "\\"):
                cut = i
                break
            i += 1
        out.append(line[:cut])
    return "\n".join(out)


def scan_template(cls_path: Path, setup_path: Path | None = None) -> TemplateCapabilities:
    caps = TemplateCapabilities()
    text = cls_path.read_text(encoding="utf-8", errors="replace")
    if setup_path and setup_path.exists():
        text += "\n" + setup_path.read_text(encoding="utf-8", errors="replace")
    text = strip_latex_comments(text)

    m = re.search(r"\\ProvidesClass\{[^}]+\}\s*\[([^\]]*)\]", text)
    if m:
        vm = re.search(r"v?(\d+\.\d+(?:\.\d+)?)", m.group(1))
        if vm:
            caps.version = vm.group(1)

    for pattern in [
        r"\\newcommand\*?\s*\{\\([A-Za-z@]+)\}",
        r"\\newcommand\*?\s*\\([A-Za-z@]+)",
        r"\\renewcommand\*?\s*\{\\([A-Za-z@]+)\}",
        r"\\renewcommand\*?\s*\\([A-Za-z@]+)",
        r"\\providecommand\*?\s*\{\\([A-Za-z@]+)\}",
        r"\\providecommand\*?\s*\\([A-Za-z@]+)",
        r"\\DeclareRobustCommand\*?\s*\{\\([A-Za-z@]+)\}",
        r"\\DeclareRobustCommand\*?\s*\\([A-Za-z@]+)",
        r"\\DeclareMathOperator\*?\s*\{\\([A-Za-z@]+)\}",
        r"\\def\s*\\([A-Za-z@]+)",
    ]:
        caps.commands.update(re.findall(pattern, text))

    for pattern in [
        r"\\newenvironment\*?\s*\{([A-Za-z@*]+)\}",
        r"\\renewenvironment\*?\s*\{([A-Za-z@*]+)\}",
        r"\\NewEnviron\s*\{([A-Za-z@*]+)\}",
        r"\\newtheorem\*?\s*\{([A-Za-z@*]+)\}",
    ]:
        caps.environments.update(re.findall(pattern, text))

    for m in re.finditer(r"\\(?:RequirePackage|usepackage)\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}", text):
        for pkg in m.group(1).split(","):
            caps.packages.add(pkg.strip())
    return caps


@dataclass
class Requirement:
    kind: str          # command | environment
    name: str
    package: str | None = None
    action: str = ""


def default_requirements() -> list[Requirement]:
    reqs: list[Requirement] = []
    # 基础排版
    for name in ["chapter", "section", "subsection", "subsubsection",
                 "textbf", "emph", "texttt", "textsuperscript", "textsubscript",
                 "footnote", "label", "ref", "caption", "clearpage"]:
        reqs.append(Requirement("command", name))
    for name in ["figure", "table", "tabular", "itemize", "enumerate",
                 "description", "equation", "aligned", "cases", "pmatrix",
                 "bmatrix", "verbatim", "center"]:
        reqs.append(Requirement("environment", name))
    # 图表
    reqs.append(Requirement("command", "includegraphics", "graphicx"))
    for name in ["toprule", "midrule", "bottomrule"]:
        reqs.append(Requirement("command", name, "booktabs"))
    reqs.append(Requirement("command", "multirow", "multirow"))
    reqs.append(Requirement("command", "multicolumn"))
    reqs.append(Requirement("command", "caption*"))
    reqs.append(Requirement("environment", "subfigure", "subcaption"))
    # 表注（thusetup.tex 已加载 threeparttable，见“表格加脚注”）
    reqs.append(Requirement("environment", "threeparttable", "threeparttable"))
    reqs.append(Requirement("environment", "tablenotes", "threeparttable"))
    # 转换器会局部重定义这两个宏，使表注版式与 Typst 侧一致
    reqs.append(Requirement("command", "TPTnoteLabel", "threeparttable"))
    reqs.append(Requirement("command", "TPTnoteSettings", "threeparttable"))
    # 文献
    reqs.append(Requirement("command", "cite", "natbib"))
    reqs.append(Requirement("command", "eqref", "amsmath"))
    # thusetup.tex 中定义的微分符号；Typst 数学里的 dif 会映射到 \dif
    reqs.append(Requirement("command", "dif"))
    # 链接
    reqs.append(Requirement("command", "href", "hyperref"))
    # 算法
    reqs.append(Requirement("environment", "algorithm", "algorithm"))
    reqs.append(Requirement("environment", "algorithmic", "algorithmic"))
    for name in ["STATE", "REQUIRE", "ENSURE", "WHILE", "ENDWHILE", "IF",
                 "ELSE", "ENDIF", "FOR", "ENDFOR", "RETURN", "COMMENT"]:
        reqs.append(Requirement("command", name, "algorithmic"))
    # 定理（模板默认只加载 amsthm，未定义具体环境）
    for name in ["theorem", "lemma", "definition", "corollary", "remark",
                 "proposition", "proof", "assumption", "example", "exercise",
                 "problem", "conjecture", "axiom"]:
        reqs.append(Requirement("environment", name, None,
                                f"请在 thusetup.tex 中为 `{name}` 添加 \\newtheorem 定义"))
    # 前后置
    for name in ["committee", "comments", "resolution", "achievements",
                 "abstract", "abstract*", "denotation", "resume",
                 "acknowledgements"]:
        reqs.append(Requirement("environment", name))
    for name in ["statement", "copyrightpage", "maketitle", "thusetup",
                 "tableofcontents", "listoffigures", "listoftables",
                 "bibliography"]:
        reqs.append(Requirement("command", name))
    return reqs


@dataclass
class RequirementResult:
    requirement: Requirement
    ok: bool
    detail: str = ""


def check_requirements(caps: TemplateCapabilities,
                       reqs: list[Requirement] | None = None) -> list[RequirementResult]:
    results: list[RequirementResult] = []
    for req in reqs or default_requirements():
        ok = False
        detail = ""
        if req.kind == "command":
            if caps.has_command(req.name) or req.name in CLASS_COMMANDS:
                ok = True
            elif req.package and req.package in caps.packages:
                exports, _ = PACKAGE_EXPORTS.get(req.package, (set(), set()))
                ok = req.name in exports
            elif req.package is None and req.name in CLASS_COMMANDS:
                ok = True
        else:
            if caps.has_env(req.name) or req.name in CLASS_ENVS:
                ok = True
            elif req.package and req.package in caps.packages:
                _, exports = PACKAGE_EXPORTS.get(req.package, (set(), set()))
                ok = req.name in exports
            elif req.package is None and req.name in CLASS_ENVS:
                ok = True
        if not ok:
            if req.package and req.package not in caps.packages:
                detail = f"宏包 `{req.package}` 未在 thuthesis.cls / thusetup.tex 中加载"
            elif req.action:
                detail = req.action
            else:
                detail = "模板中未找到该定义"
        results.append(RequirementResult(req, ok, detail))
    return results
