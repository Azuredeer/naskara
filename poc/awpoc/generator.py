"""Generator deterministik: Document JSON + resolved template -> LaTeX source.

ATURAN DESAIN (ADR-006):
- Kode ini TIDAK berisi nilai format apa pun (margin, font, spasi, label
  caption, judul daftar, gaya sitasi, dll.).
- Kode ini hanya memetakan node ke macro semantik `\\usk...`. Arti visual
  setiap macro ditentukan layout pack dari konfigurasi template.
- Semua teks pengguna lewat `escape_tex`; isi persamaan lewat `check_math`.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from . import LAYOUT_PACK_DIR
from .bib import references_to_bib
from .escape import escape_tex
from .mathguard import check_math
from .validate import find_asset, layout_pack_manifest, registry, require_valid


class Tex(str):
    """String yang SUDAH berupa LaTeX aman (tidak di-escape lagi oleh Jinja)."""


@dataclass(frozen=True)
class GeneratedSource:
    main_tex: str
    bib: str
    assets: dict[str, Path]  # nama file di workdir -> path sumber (aset pengguna + support file pack)


LABEL_PREFIX = {"figure": "fig", "table": "tab", "equation": "eq", "heading": "sec"}

GENERATED_MACROS = {
    "cover": r"\uskCover",
    "toc": r"\uskTableOfContents",
    "list_of_figures": r"\uskListOfFigures",
    "list_of_tables": r"\uskListOfTables",
    "bibliography": r"\uskBibliography",
}

MARK_MACROS = {
    "bold": r"\textbf",
    "italic": r"\textit",
    "underline": r"\uskUnderline",
    "superscript": r"\textsuperscript",
    "subscript": r"\textsubscript",
}
MARK_ORDER = ["bold", "italic", "underline", "superscript", "subscript"]

HEADING_MACROS = {1: r"\uskSection", 2: r"\uskSubsection", 3: r"\uskSubsubsection"}


def label(kind: str, node_id: str) -> str:
    # node_id sudah dibatasi schema ke [A-Za-z0-9_-]
    return f"{LABEL_PREFIX[kind]}:{node_id}"


class _Body:
    """Mengubah konten dokumen menjadi badan LaTeX."""

    def __init__(self, document: dict, asset_dir: Path | None):
        self.document = document
        self.asset_dir = asset_dir
        self.assets: dict[str, Path] = {}
        self.target_types: dict[str, str] = {}
        for sec in document["sections"]:
            self._index_targets(sec["content"]["content"])

    def _index_targets(self, nodes: list) -> None:
        for n in nodes:
            if not isinstance(n, dict):
                continue
            attrs = n.get("attrs") or {}
            if n["type"] in LABEL_PREFIX and "id" in attrs:
                self.target_types[attrs["id"]] = n["type"]
            if isinstance(n.get("content"), list):
                self._index_targets(n["content"])

    # -- inline ---------------------------------------------------------------
    def inline(self, nodes: list[dict]) -> str:
        return "".join(self._inline_node(n) for n in nodes)

    def _inline_node(self, n: dict) -> str:
        t = n["type"]
        if t == "text":
            out = escape_tex(n["text"])
            marks = {m["type"] for m in n.get("marks", [])}
            for m in reversed(MARK_ORDER):  # urutan tetap -> deterministik
                if m in marks:
                    out = f"{MARK_MACROS[m]}{{{out}}}"
            return out
        if t == "hard_break":
            return r"\newline{}"
        if t == "citation":
            a = n["attrs"]
            keys = ",".join(a["reference_ids"])
            loc = escape_tex(a.get("locator") or "")
            macro = r"\uskCiteNarrative" if a.get("mode") == "narrative" else r"\uskCite"
            return f"{macro}{{{loc}}}{{{keys}}}"
        if t == "cross_ref":
            target = n["attrs"]["target_id"]
            kind = self.target_types[target]
            macro = {"figure": r"\uskFigureRef", "table": r"\uskTableRef",
                     "equation": r"\uskEquationRef", "heading": r"\uskHeadingRef"}[kind]
            return f"{macro}{{{label(kind, target)}}}"
        if t == "footnote":
            return rf"\footnote{{{self.inline(n['content'])}}}"
        raise ValueError(f"inline node tidak dikenal: {t}")  # dicegah oleh validasi

    # -- block ----------------------------------------------------------------
    def blocks(self, nodes: list[dict]) -> str:
        return "".join(self._block(n) for n in nodes)

    def _block(self, n: dict) -> str:
        t = n["type"]
        nid = (n.get("attrs") or {}).get("id", "")
        marker = f"% node:{nid}\n"  # untuk memetakan error compiler ke node
        if t == "paragraph":
            return f"{marker}{self.inline(n.get('content', []))}\\par\n\n"
        if t == "heading":
            macro = HEADING_MACROS[n["attrs"]["level"]]
            return f"{marker}{macro}{{{self.inline(n['content'])}}}\\label{{{label('heading', nid)}}}\n\n"
        if t in ("bullet_list", "ordered_list"):
            env = "itemize" if t == "bullet_list" else "enumerate"
            items = "".join(f"\\item{{}} {self._list_item(li)}" for li in n["content"])
            return f"{marker}\\begin{{{env}}}\n{items}\\end{{{env}}}\n\n"
        if t == "blockquote":
            return f"{marker}\\begin{{uskQuote}}\n{self.blocks(n['content'])}\\end{{uskQuote}}\n\n"
        if t == "page_break":
            return f"{marker}\\uskPageBreak\n\n"
        if t == "equation":
            src = n["attrs"]["latex_math"]
            check_math(src)  # pertahanan berlapis: validasi ulang tepat sebelum dipakai
            if n["attrs"].get("numbered", True):
                return (f"{marker}\\begin{{equation}}\\label{{{label('equation', nid)}}}\n"
                        f"{src}\n\\end{{equation}}\n\n")
            return f"{marker}\\begin{{equation*}}\n{src}\n\\end{{equation*}}\n\n"
        if t == "figure":
            a = n["attrs"]
            src_path = find_asset(self.asset_dir, a["asset_id"]) if self.asset_dir else None
            if src_path is None:
                raise ValueError(f"aset tidak ditemukan: {a['asset_id']}")
            name = f"assets/{a['asset_id']}{src_path.suffix.lower()}"
            self.assets[name] = src_path
            ratio = f"{a.get('width_ratio', 0.8):.3f}"
            return (f"{marker}\\uskFigure{{{name}}}{{{ratio}}}"
                    f"{{{escape_tex(a['caption'])}}}{{{label('figure', nid)}}}\n\n")
        if t == "table":
            return marker + self._table(n)
        raise ValueError(f"block node tidak dikenal: {t}")  # dicegah oleh validasi

    def _list_item(self, li: dict) -> str:
        out: list[str] = []
        for child in li["content"]:
            if child["type"] == "paragraph":
                if out:
                    out.append("\\par ")
                out.append(self.inline(child.get("content", [])))
            else:  # nested list
                out.append("\n" + self._block(child))
        return "".join(out) + "\n"

    def _table(self, n: dict) -> str:
        rows = n["content"]
        ncols = max(sum((c.get("attrs") or {}).get("colspan", 1) for c in r["content"]) for r in rows)
        lines = []
        for i, row in enumerate(rows):
            cells = []
            is_header = all((c.get("attrs") or {}).get("header") for c in row["content"])
            for c in row["content"]:
                attrs = c.get("attrs") or {}
                text = "\\par ".join(self.inline(p.get("content", [])) for p in c["content"])
                if attrs.get("header"):
                    text = f"\\uskTableHeader{{{text}}}"
                span = attrs.get("colspan", 1)
                if span > 1:
                    text = f"\\multicolumn{{{span}}}{{l}}{{{text}}}"
                cells.append(text)
            filled = sum((c.get("attrs") or {}).get("colspan", 1) for c in row["content"])
            cells.extend([""] * (ncols - filled))
            lines.append(" & ".join(cells) + r" \\")
            if is_header and i == 0:
                lines.append(r"\uskTableHeadRule")
        body = "\n".join(lines)
        return (f"\\begin{{uskTable}}{{{escape_tex(n['attrs']['caption'])}}}"
                f"{{{label('table', n['attrs']['id'])}}}{{{ncols}}}\n{body}\n\\end{{uskTable}}\n\n")

    # -- sections -------------------------------------------------------------
    def document_body(self, template: dict) -> str:
        out: list[str] = []
        sections_by_key: dict[str, list[dict]] = {}
        for sec in self.document["sections"]:
            sections_by_key.setdefault(sec["section_key"], []).append(sec)

        main_started = False
        appendix_started = False
        out.append("\\uskFrontMatter\n\n")
        for item in template["structure"]:
            if item["kind"] == "generated":
                if item["source"] == "bibliography":
                    out.append("\\uskBackMatter\n\n")
                out.append(f"{GENERATED_MACROS[item['source']]}\n\n")
                continue
            for sec in sections_by_key.get(item["key"], []):
                render_as = item["render_as"]
                if render_as == "chapter" and not main_started:
                    out.append("\\uskMainMatter\n\n")
                    main_started = True
                if render_as == "appendix" and not appendix_started:
                    out.append("\\uskAppendixStart\n\n")
                    appendix_started = True
                title = sec.get("title") or item.get("title") or ""
                out.append(f"% section:{sec['id']}\n")
                if render_as == "unnumbered_chapter":
                    out.append(f"\\uskUnnumberedChapter{{{escape_tex(title)}}}\n\n")
                else:
                    out.append(f"\\uskChapter{{{escape_tex(title)}}}\\label{{chap:{sec['id']}}}\n\n")
                out.append(self.blocks(sec["content"]["content"]))
        return "".join(out)


def _flatten_rules(template: dict) -> dict[str, Any]:
    return {k: r["value"] for k, r in sorted(template["rules"].items())}


def _jinja_env(pack_dir: Path) -> Environment:
    def finalize(value: Any) -> str:
        # Semua nilai yang tidak ditandai Tex di-escape. Angka diformat tetap.
        if isinstance(value, Tex):
            return value
        if isinstance(value, bool):
            raise TypeError("boolean tidak boleh dicetak langsung ke LaTeX")
        if isinstance(value, (int, float)):
            return format(value, "g")
        if value is None:
            raise TypeError("nilai None dicetak ke LaTeX (rule belum diketahui?)")
        return escape_tex(str(value))

    env = Environment(
        loader=FileSystemLoader(str(pack_dir)),
        block_start_string="<%", block_end_string="%>",
        variable_start_string="<<", variable_end_string=">>",
        comment_start_string="<#", comment_end_string="#>",
        trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True,
        undefined=StrictUndefined, finalize=finalize, autoescape=False,
    )
    env.filters["len"] = lambda v: Tex(f"{format(v['amount'], 'g')}{v['unit']}")
    return env


def generate(
    document: dict,
    template: dict,
    references: list[dict],
    asset_dir: Path | None,
) -> GeneratedSource:
    require_valid(document, template, references, asset_dir)
    pack = template["template"]["layout_pack"]["name"]
    body = _Body(document, asset_dir)
    body_tex = body.document_body(template)
    reg = registry()
    rules = _flatten_rules(template)

    ctx = {
        "rule": rules,
        "paper": reg["catalog"]["paper_sizes"][rules["page.paper_size"]],
        "font": reg["catalog"]["fonts"][rules["typography.font_family"]],
        "meta": document["metadata"],
        "is_dummy": template["template"]["is_dummy"],
        "template_code": template["template"]["code"],
        "body": Tex(body_tex),
        "has_bibliography": any(s.get("source") == "bibliography" for s in template["structure"]),
        # ID PDF dari hash konten + konfigurasi -> PDF byte-identik antar render (untuk cache)
        "pdf_id": Tex("<" + hashlib.sha256(
            (body_tex + json.dumps(rules, sort_keys=True) + json.dumps(template["template"]["layout_pack"]))
            .encode("utf-8")).hexdigest()[:32].upper() + ">"),
    }
    main_tex = _jinja_env(LAYOUT_PACK_DIR / pack).get_template("main.tex.j2").render(ctx)

    cited = sorted({
        rid
        for sec in document["sections"]
        for rid in _cited_ids(sec["content"]["content"])
    })
    bib = references_to_bib([r for r in references if r["id"] in cited])
    files = dict(body.assets)
    for name in layout_pack_manifest(pack).get("support_files", []):
        files[name] = LAYOUT_PACK_DIR / pack / name
    return GeneratedSource(main_tex=main_tex, bib=bib, assets=dict(sorted(files.items())))


def _cited_ids(nodes: Any):
    if isinstance(nodes, list):
        for n in nodes:
            yield from _cited_ids(n)
    elif isinstance(nodes, dict):
        if nodes.get("type") == "citation":
            yield from nodes["attrs"]["reference_ids"]
        if isinstance(nodes.get("content"), list):
            yield from _cited_ids(nodes["content"])
