"""ref.bib 处理：提取 key、做 BibTeX 字段兼容。"""

from __future__ import annotations

import re
from pathlib import Path


ENTRY_RE = re.compile(r"@(\w+)\s*[{(]\s*([^,\s]+)\s*,")


def parse_bib_keys(text: str) -> set[str]:
    keys: set[str] = set()
    for m in ENTRY_RE.finditer(text):
        if m.group(1).lower() in ("comment", "string", "preamble"):
            continue
        keys.add(m.group(2))
    return keys


def find_entry_spans(text: str) -> list[tuple[int, int, str]]:
    """返回 (entry_start, entry_end, key)。entry_end 指向右括号之后。"""
    spans: list[tuple[int, int, str]] = []
    for m in ENTRY_RE.finditer(text):
        typ = m.group(1).lower()
        if typ in ("comment", "string", "preamble"):
            continue
        open_pos = text.find("{", m.start())
        alt = text.find("(", m.start())
        if open_pos < 0 or (0 <= alt < open_pos):
            open_ch, close_ch = "(", ")"
            open_pos = alt
        else:
            open_ch, close_ch = "{", "}"
        if open_pos < 0:
            continue
        depth = 0
        i = open_pos
        in_str = False
        while i < len(text):
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != "\\"):
                in_str = not in_str
            elif not in_str:
                if ch == open_ch:
                    depth += 1
                elif ch == close_ch:
                    depth -= 1
                    if depth == 0:
                        spans.append((m.start(), i + 1, m.group(2)))
                        break
            i += 1
    return spans


def field_start(body: str, name: str) -> int | None:
    """Locate an assignment after a top-level comma, including compact exports."""
    pattern = re.compile(rf"\s*{re.escape(name)}\s*=\s*", re.I)
    depth = 0
    quoted = escaped = False
    for i, char in enumerate(body):
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == '"' and not depth:
            quoted = not quoted
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        elif char == "," and not quoted and not depth:
            match = pattern.match(body, i + 1)
            if match:
                return match.end()
    return None


def get_field(body: str, name: str) -> str | None:
    i = field_start(body, name)
    if i is None:
        return None
    while i < len(body) and body[i] in " \t\r\n":
        i += 1
    if i >= len(body):
        return None
    if body[i] == "{":
        depth = 0
        j = i
        while j < len(body):
            if body[j] == "{" and (j == 0 or body[j - 1] != "\\"):
                depth += 1
            elif body[j] == "}" and (j == 0 or body[j - 1] != "\\"):
                depth -= 1
                if depth == 0:
                    return body[i + 1:j]
            j += 1
        return None
    if body[i] == '"':
        j = i + 1
        while j < len(body) and body[j] != '"':
            j += 2 if body[j] == "\\" else 1
        return body[i + 1:j]
    m2 = re.match(r"([^,\n]+)", body[i:])
    return m2.group(1).strip() if m2 else None


def has_field(body: str, name: str) -> bool:
    return field_start(body, name) is not None


def normalize_bib(text: str) -> tuple[str, list[str]]:
    """为 BibTeX 补上 journal/year/address 等别名字段；返回 (新文本, 说明)。"""
    notes: list[str] = []
    spans = find_entry_spans(text)
    if not spans:
        return text, notes
    out: list[str] = []
    last = 0
    for start, end, key in spans:
        out.append(text[last:start])
        entry = text[start:end]
        open_pos = min(p for p in (entry.find("{"), entry.find("(")) if p >= 0)
        open_ch = entry[open_pos]
        close_ch = "}" if open_ch == "{" else ")"
        body = entry[open_pos + 1:-1]
        additions: list[str] = []
        kind = entry[1:open_pos].strip().lower()
        if kind in ("report", "thesis"):
            # ThuThesis 7.7.1's BST otherwise treats these BibLaTeX types as [Z].
            target = "techreport"
            if kind == "thesis":
                degree = (get_field(body, "type") or "").lower()
                target = "mastersthesis" if "master" in degree or degree == "mathesis" or "硕士" in degree else "phdthesis"
                institution = get_field(body, "institution")
                if institution and not has_field(body, "school"):
                    additions.append(f"school = {{{institution}}}")
            entry = "@" + target + entry[open_pos:]
            open_pos = len(target) + 1
            notes.append(f"{key}: @{kind} → @{target}")
        if not has_field(body, "journal"):
            val = get_field(body, "journaltitle")
            if val:
                additions.append(f"journal = {{{val}}}")
                notes.append(f"{key}: journaltitle → journal")
        if not has_field(body, "year"):
            val = get_field(body, "date")
            if val:
                year = re.match(r"\s*(\d{4})", val)
                if year:
                    additions.append(f"year = {{{year.group(1)}}}")
                    notes.append(f"{key}: date → year")
        if not has_field(body, "address"):
            val = get_field(body, "location")
            if val:
                additions.append(f"address = {{{val}}}")
                notes.append(f"{key}: location → address")
        if additions:
            key_end = body.find(",")
            if key_end >= 0:
                body = (body[:key_end + 1] + "\n  " +
                        ",\n  ".join(additions) + ",\n" + body[key_end + 1:])
            else:
                body = body + ",\n  " + ",\n  ".join(additions)
            entry = entry[:open_pos + 1] + body + close_ch
        out.append(entry)
        last = end
    out.append(text[last:])
    return "".join(out), notes


def write_normalized_bib(src: Path, dst: Path) -> tuple[set[str], list[str]]:
    text = src.read_text(encoding="utf-8")
    keys = parse_bib_keys(text)
    normalized, notes = normalize_bib(text)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(normalized, encoding="utf-8")
    return keys, notes
