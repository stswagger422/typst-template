"""convert.toml 配置。"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_CONFIG: dict = {
    "paths": {
        "typst_root": ".",
        "main": "main.typ",
        "metadata": "metadata.typ",
        "bib": "ref.bib",
        "thuthesis_root": "",
        "template_source": "",
        "profile": "thuthesis_profile.toml",
    },
    "output": {
        "main": "main-typst.tex",
        "thusetup": "thusetup-typst.tex",
        "data_dir": "data/generated",
        "figures_dir": "figures/generated",
        "bib_target": "ref/refs-typst.bib",
        "report": "conversion-report.md",
    },
}


@dataclass
class Config:
    path: Path
    raw: dict = field(default_factory=dict)

    @property
    def typst_root(self) -> Path:
        val = self.raw.get("paths", {}).get("typst_root", ".")
        p = Path(val)
        return p if p.is_absolute() else (self.path.parent / p).resolve()

    def typst_path(self, key: str, default: str) -> Path:
        val = self.raw.get("paths", {}).get(key, default)
        p = Path(val)
        return p if p.is_absolute() else (self.typst_root / p)

    @property
    def main_typ(self) -> Path:
        return self.typst_path("main", "main.typ")

    @property
    def metadata_typ(self) -> Path:
        return self.typst_path("metadata", "metadata.typ")

    @property
    def bib_path(self) -> Path:
        return self.typst_path("bib", "ref.bib")

    @property
    def profile_path(self) -> Path:
        val = self.raw.get("paths", {}).get("profile", "thuthesis_profile.toml")
        p = Path(val)
        # profile 与 convert.toml 放在一起
        return p if p.is_absolute() else (self.path.parent / p)

    @property
    def thuthesis_root(self) -> Path | None:
        val = self.raw.get("paths", {}).get("thuthesis_root", "")
        if not val:
            return None
        p = Path(val)
        return p if p.is_absolute() else (self.path.parent / p).resolve()

    @property
    def template_source(self) -> Path | None:
        val = self.raw.get("paths", {}).get("template_source", "")
        if not val:
            return None
        p = Path(val)
        return p if p.is_absolute() else (self.path.parent / p).resolve()

    def out(self, key: str, default: str) -> str:
        return self.raw.get("output", {}).get(key, default)

    @property
    def out_main(self) -> str:
        return self.out("main", "main-typst.tex")

    @property
    def out_thusetup(self) -> str:
        return self.out("thusetup", "thusetup-typst.tex")

    @property
    def out_data_dir(self) -> str:
        return self.out("data_dir", "data/generated")

    @property
    def out_figures_dir(self) -> str:
        return self.out("figures_dir", "figures/generated")

    @property
    def out_bib_target(self) -> str:
        return self.out("bib_target", "ref/refs-typst.bib")

    @property
    def out_report(self) -> str:
        return self.out("report", "conversion-report.md")


def _merge(base: dict, override: dict) -> dict:
    out = {k: (v.copy() if isinstance(v, dict) else v) for k, v in base.items()}
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: Path) -> Config:
    with path.open("rb") as f:
        data = tomllib.load(f)
    return Config(path=path.resolve(), raw=_merge(DEFAULT_CONFIG, data))
