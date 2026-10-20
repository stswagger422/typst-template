"""thuthesis 模板 profile：把模板差异集中在这里，模板升级时优先改 TOML。"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


DEFAULTS: dict = {
    "document": {
        "degree": "doctor",
        "degree_category": "工学博士",
        "degree_category_en": "",
        "include_spine": False,
    },
    "bibliography": {
        "backend": "bibtex",
        "style": "thuthesis-numeric",
    },
    "metadata": {
        "论文题目": "title",
        "论文题目_英": "title*",
        "作者名": "author",
        "作者_英": "author*",
        "院系": "department",
        "专业": "discipline",
        "专业_英": "discipline*",
        "导师": "supervisor",
        "导师_英": "supervisor*",
        "副导师": "associate-supervisor",
        "副导师_英": "associate-supervisor*",
        "日期": "date",
        "关键词": "keywords",
        "关键词_英": "keywords*",
    },
    "latex": {
        "committee_name": "学位论文指导小组、公开评阅人和答辩委员会名单",
        "committee_columns": ["3cm", "3cm", "9cm"],
        "defense_columns": ["2.75cm", "2.98cm", "4.63cm", "4.63cm"],
        "denotation_width": "3cm",
        "statement": True,
    },
}


def _merge(base: dict, override: dict) -> dict:
    out = {k: (v.copy() if isinstance(v, dict) else v) for k, v in base.items()}
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


@dataclass
class Profile:
    data: dict = field(default_factory=lambda: _merge(DEFAULTS, {}))

    @property
    def document(self) -> dict:
        return self.data.get("document", {})

    @property
    def bibliography(self) -> dict:
        return self.data.get("bibliography", {})

    @property
    def metadata_map(self) -> dict:
        return self.data.get("metadata", {})

    @property
    def latex(self) -> dict:
        return self.data.get("latex", {})

    def get(self, section: str, key: str, default=None):
        return self.data.get(section, {}).get(key, default)


def load_profile(path: Path | None) -> Profile:
    if path and path.is_file():
        with path.open("rb") as f:
            data = tomllib.load(f)
        return Profile(_merge(DEFAULTS, data))
    return Profile()
