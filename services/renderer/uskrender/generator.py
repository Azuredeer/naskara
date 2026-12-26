"""Generator deterministik: Document JSON + resolved template -> LaTeX source.

ATURAN DESAIN (ADR-006):
- Kode ini TIDAK berisi nilai format apa pun (margin, font, spasi, label
  caption, judul daftar, gaya sitasi, dll.).
- Kode ini hanya memetakan node ke macro semantik `\\usk...`. Arti visual
  setiap macro ditentukan layout pack dari konfigurasi template.
- Semua teks pengguna lewat `escape_tex`; isi persamaan lewat `check_math`.
"""

import hashlib
import json
import re
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from uskcore.document import validate_complete, validate_draft
from uskcore.mathguard import check_math
from uskcore.options import for_document
from uskcore.paths import layout_pack_dir
from uskcore.validate import layout_pack_manifest, registry, to_unit, validate_template

from .bib import references_to_bib
from .escape import escape_tex

ASSET_EXTENSIONS = (".png", ".jpg", ".jpeg")
_LOGO_WIDTH = re.compile(r"^(\d{1,2}(?:\.\d{1,2})?)(cm|mm)$")


def _logo_width(value: object) -> str:
    """Lebar logo sampul dari param template (mis. "5cm" = diameter logo menurut pedoman); bawaan 3.5cm."""
    m = _LOGO_WIDTH.match(str(value or "").strip())
    if not m:
        return "3.5cm"
    cm = float(m.group(1)) / (10 if m.group(2) == "mm" else 1)
    return f"{min(max(cm, 1.0), 8.0):g}cm"


class ValidationFailed(ValueError):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def find_asset(asset_dir: Path, asset_id: str) -> Path | None:
    """Aset disiapkan pemanggil di asset_dir dengan nama `<asset_id>.<ext>` (sudah disanitasi saat upload)."""
    for ext in ASSET_EXTENSIONS:
        p = asset_dir / f"{asset_id}{ext}"
        if p.is_file():
            return p
    return None


_VALID_TEMPLATES: set[str] = set()


def require_valid(document: dict, template: dict, references: list[dict], asset_dir: Path | None,
                  draft: bool = False) -> None:
    """Final: dokumen harus lengkap. Draf: cukup aman dicetak (struktur, aset, sitasi, persamaan valid)."""
    key = hashlib.sha256(json.dumps(template, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    if key not in _VALID_TEMPLATES:  # snapshot template beku: cukup divalidasi sekali per proses
        t = validate_template(template)
        if not t.ok:
            raise ValidationFailed(t.errors)
        _VALID_TEMPLATES.add(key)
    asset_ids = {p.stem for p in asset_dir.iterdir()} if asset_dir is not None and asset_dir.is_dir() else set()
    check = validate_draft if draft else validate_complete
    d = check(document, template, asset_ids=asset_ids, reference_ids={r["id"] for r in references})
    if not d.ok:
        raise ValidationFailed(d.errors)


# Gaya garis tabel → (atas, bawah judul kolom, bawah, antar-baris, garis tegak). Nilai sama dengan
# table.attrs.border_style di schema dan lib/editor/table-style.ts (web).
TABLE_BORDERS = {
    "three_line": (r"\toprule", r"\midrule", r"\bottomrule", "", False),
    "grid": (r"\hline", r"\hline", r"\hline", r"\hline", True),
    "rows": (r"\hline", r"\hline", r"\hline", r"\hline", False),
    "header_line": ("", r"\hline", "", "", False),
    "header_box": (r"\toprule", r"\midrule", "", "", False),
    "none": ("", "", "", "", False),
}


def column_spec(ncols: int, width_ratio: float | None = None, col_widths: list[float] | None = None,
                vlines: bool = False) -> str:
    """Spesifikasi kolom longtable: lebar total = width_ratio x lebar teks (dibatasi 0,3-1), dibagi menurut
    proporsi col_widths (atau rata). Lebar kolom = (total - padding semua kolom) x proporsi, jadi tabel tidak
    pernah melebihi margin. Angka ditulis sebagai bilangan bulat permil agar aman di \\dimexpr."""
    ratio = min(max(float(width_ratio or 1), 0.3), 1.0)
    weights = [float(w) for w in (col_widths or []) if isinstance(w, (int, float)) and w > 0]
    if len(weights) != ncols:
        weights = [1.0] * ncols
    total = sum(weights)
    permille = [round(1000 * w / total) for w in weights]
    r = round(1000 * ratio)
    cols = [f">{{\\raggedright\\arraybackslash}}p{{\\dimexpr(\\linewidth*{r}/1000-{2 * ncols}\\tabcolsep)*{p}/1000\\relax}}"
            for p in permille]
    return ("|" + "|".join(cols) + "|") if vlines else "".join(cols)


class Tex(str):
    """String yang SUDAH berupa LaTeX aman (tidak di-escape lagi oleh Jinja)."""


@dataclass(frozen=True)
class GeneratedSource:
    main_tex: str
    bib: str
    assets: dict[str, Path]  # nama file di workdir -> path sumber (aset pengguna + support file pack)
    # Bagian dokumen sesuai urutan cetak, untuk ekspor sebagian: [{"id", "label"}]; indeks = nomor penanda
    # \uskPart{n} di main.tex (renderer menulis bagian tiap halaman ke main.parts).
    parts: list[dict] = field(default_factory=list)


LABEL_PREFIX = {"figure": "fig", "table": "tab", "equation": "eq", "heading": "sec"}

PART_LABEL = {"title_page": "Halaman sampul", "cover": "Halaman sampul", "approval_page": "Halaman pengesahan",
              "statement": "Halaman pernyataan", "toc": "Daftar isi", "list_of_figures": "Daftar gambar",
              "list_of_tables": "Daftar tabel", "list_of_appendices": "Daftar lampiran", "bibliography": "Daftar pustaka"}

GENERATED_MACROS = {
    "toc": r"\uskTableOfContents",
    "list_of_figures": r"\uskListOfFigures",
    "list_of_tables": r"\uskListOfTables",
    "list_of_appendices": r"\uskListOfAppendices",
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

    def __init__(self, document: dict, asset_dir: Path | None, draft: bool = False,
                 required_meta: frozenset[str] = frozenset()):
        self.document = document
        self.asset_dir = asset_dir
        # Draf: data wajib yang belum diisi dicetak sebagai penanda "[… belum diisi]" agar tidak terlewat.
        self.draft = draft
        self.required_meta = required_meta
        self.assets: dict[str, Path] = {}
        self.target_types: dict[str, str] = {}
        self.parts: list[dict] = []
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

    def _row(self, row: dict, ncols: int) -> str:
        cells = []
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
        return " & ".join(cells) + r" \\"

    def _table(self, n: dict) -> str:
        rows = n["content"]
        ncols = max(sum((c.get("attrs") or {}).get("colspan", 1) for c in r["content"]) for r in rows)
        n_head = 0
        for r in rows:  # baris judul kolom = baris awal yang semua selnya header
            if all((c.get("attrs") or {}).get("header") for c in r["content"]):
                n_head += 1
            else:
                break
        top, mid, bottom, sep, vlines = TABLE_BORDERS.get(n["attrs"].get("border_style") or "three_line",
                                                         TABLE_BORDERS["three_line"])
        head = "\n".join(self._row(r, ncols) for r in rows[:n_head])
        body_rows = [self._row(r, ncols) for r in rows[n_head:]]
        if not head and mid and n["attrs"].get("border_style") in ("header_line", "header_box") and len(body_rows) > 1:
            body_rows[0] += mid  # "satu garis" tanpa baris judul kolom: garis di bawah baris pertama
        body = f"\n{sep}\n".join(body_rows) if sep else "\n".join(body_rows)
        note = escape_tex(n["attrs"].get("note") or "")
        spec = column_spec(ncols, n["attrs"].get("width_ratio"), n["attrs"].get("col_widths"), vlines)
        style = f"\\uskTableRules{{{top}}}{{{mid}}}{{{bottom}}}"
        if not n["attrs"].get("numbered", True):
            # Tabel tanpa nomor & judul (biodata, rincian biaya): tidak masuk Daftar Tabel.
            out = [style, f"\\uskTableBeginPlain{{{spec}}}"]
            if head:
                out += [head, r"\uskTableFirstHead", head, r"\uskTableRepeatHead"]
            out += [body, f"\\uskTableEndPlain{{{note}}}"]
            return "\n".join(out) + "\n\n"
        cap = escape_tex(n["attrs"]["caption"])
        lab = label("table", n["attrs"]["id"])
        out = [style, f"\\uskTableBegin{{{spec}}}{{{cap}}}{{{lab}}}"]
        if head:
            out += [head, r"\uskTableFirstHead", head, r"\uskTableRepeatHead"]
        out += [body, f"\\uskTableEnd{{{cap}}}{{{lab}}}{{{note}}}"]
        return "\n".join(out) + "\n\n"

    # -- halaman dari metadata (judul, pengesahan, pernyataan) ----------------
    def value(self, path: str) -> str:
        v = _lookup(self.document["metadata"], path)
        if not v and self.draft and path in self.required_meta:
            return f"[{META_LABEL.get(path, path.replace('_', ' '))} belum diisi]"
        return v

    def fill(self, text: str) -> str:
        """Isi placeholder {field.sub.0} dari metadata; semua bagian di-escape."""
        lines = []
        for line in text.split("\n"):
            parts = PLACEHOLDER.split(line)
            out = []
            for i, part in enumerate(parts):
                out.append(escape_tex(part) if i % 2 == 0 else escape_tex(self.value(part)))
            lines.append("".join(out))
        return r"\newline{}".join(lines)

    def _fields(self, row: str) -> list[str]:
        return [self.fill(x) for x in row.split("|")]

    def _title_page(self, item: dict) -> str:
        p = item.get("params", {})
        m = self.document["metadata"]
        logo = r"\uskLogoPlaceholder"
        if p.get("logo_asset") and self.asset_dir is not None:
            src = find_asset(self.asset_dir, p["logo_asset"])
            if src is not None:
                name = f"assets/{p['logo_asset']}{src.suffix.lower()}"
                self.assets[name] = src
                logo = f"\\includegraphics[width={_logo_width(p.get('logo_width'))}]{{{name}}}"
        footer = p.get("institution_lines") or [x for x in (m.get("study_program"), m.get("faculty"),
                                                              str(m["year"]) if m.get("year") else None) if x]
        out = [f"\\uskTitlePage{{{escape_tex(self.value('title'))}}}{{{self.fill(p.get('doc_type', ''))}}}"
               f"{{{self.fill(p.get('purpose', ''))}}}{{{self.fill(p.get('by_label', ''))}}}"
               f"{{{escape_tex(self.value('author'))}}}{{{escape_tex(self.value('student_id'))}}}{{{logo}}}"]
        out.append(self._toc_entry(item, front=True))
        out.append("\\uskTitlePageFooter{" + r"\\".join(self.fill(x) for x in footer) + "}")
        return "\n".join(x for x in out if x) + "\n\n"

    def _identity(self, rows: list[str], indent: str | None = None, spacing: str | None = None) -> str:
        cells = "".join(f"\\uskIdentityRow{{{a}}}{{{b}}}" for a, b in (self._fields(r)[:2] for r in rows))
        opt = f"[{indent}]" if indent else ""
        body = f"\\begin{{uskIdentity}}{opt}{cells}\\end{{uskIdentity}}"
        return f"{{\\renewcommand{{\\uskIdentitySpasi}}{{{spacing}}}{body}}}" if spacing else body

    def _spacing_param(self, value: str | None) -> str | None:
        """Param jarak baris: angka (kelipatan spasi tunggal) atau "body" (= typography.line_spacing)."""
        if not value:
            return None
        if value == "body":
            value = getattr(self, "rules", {}).get("typography.line_spacing")
        try:
            return format(float(value), "g")
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _hide_page(item: dict) -> str:
        return "\\uskHidePageNumber" if item.get("hide_page_number") else ""

    def _signatures(self, rows: list[str]) -> str:
        left, right = (self._fields(r) + ["", "", ""] for r in (rows + ["||"])[:2])
        return f"\\uskSignaturePair{{{left[0]}}}{{{left[1]}}}{{{left[2]}}}{{{right[0]}}}{{{right[1]}}}{{{right[2]}}}"

    def _approval_page(self, item: dict) -> str:
        p = item.get("params", {})
        # Judul bahasa Inggris hanya bila pedoman memintanya (FMIPA ya, FKP tidak).
        title_en = escape_tex(self.value("title_en")) if "title_en" in item.get("requires_metadata", []) else ""
        out = [f"\\uskApprovalHead{{{self.fill(p.get('heading', ''))}}}{{{escape_tex(self.value('title'))}}}"
               f"{{{title_en}}}{{{self.fill(p.get('by_label', ''))}}}",
               self._hide_page(item),
               self._toc_entry(item, front=True),
               self._identity(p.get("identity", []))]
        # Halaman dengan banyak penanda tangan (mis. Dewan Penguji + Dekan, FH) memakai spasi tunggal agar muat
        # satu halaman, sama seperti param line_spacing halaman pernyataan.
        spacing = self._spacing_param(p.get("line_spacing"))
        if spacing:
            out.append(f"\\begingroup\\uskSetSpasi{{{spacing}}}")
        for label_key, sig_key in (("approve_label", "signatures_1"), ("acknowledge_label", "signatures_2")):
            if p.get(sig_key):
                out.append(f"\\uskCenterLabel{{{self.fill(p.get(label_key, ''))}}}")
                out.append(self._signatures(p[sig_key]))
        if spacing:
            out.append("\\par\\endgroup")
        out.append("\\uskFormFooter{" + r"\\".join(self.fill(x) for x in p.get("footer", [])) + "}")
        return "\n".join(x for x in out if x) + "\n\n"

    def _statement(self, item: dict) -> str:
        p = item.get("params", {})
        out = [f"\\uskStatementHead{{{self.fill(item.get('title') or '')}}}", self._hide_page(item),
               self._toc_entry(item, front=True)]
        # Sesuai template resmi FMIPA (Lampiran 9): identitas menjorok selebar indentasi paragraf (bukan indentasi
        # halaman pengesahan); paragraf rata kiri tanpa indentasi dengan satu baris kosong di antaranya.
        indent = p.get("identity_indent") or getattr(self, "rules", {}).get("paragraph.first_line_indent")
        indent_tex = f"{format(indent['amount'], 'g')}{indent['unit']}" if isinstance(indent, dict) else None
        # Halaman padat (mis. Lampiran 16) memakai spasi tunggal agar muat satu halaman seperti template resmi.
        if p.get("line_spacing"):
            out.append(f"\\begingroup\\uskSetSpasi{{{format(float(p['line_spacing']), 'g')}}}"
                       + ("\\small" if p.get("compact") else ""))
        if p.get("intro"):
            out.append(f"\\noindent {self.fill(p['intro'])}\\par")
        if p.get("identity"):
            out.append(self._identity(p["identity"], indent_tex, self._spacing_param(p.get("identity_line_spacing"))))
        gap = format(float(p.get("paragraph_gap", 1)), "g")
        out += [f"\\par\\vspace{{{gap}\\uskSpasi}}\\noindent {self.fill(par)}\\par\n" for par in p.get("paragraphs", [])]
        # Tanpa blok tanda tangan bila semua isiannya kosong (mis. orisinalitas FKG: tanda tangan di baris identitas)
        if any(p.get(k) for k in ("place_date", "closing_label", "signer_name", "signer_id")):
            out.append(f"\\uskSignatureBlock{{{self.fill(p.get('place_date', ''))}}}{{{self.fill(p.get('closing_label', ''))}}}"
                       f"{{{self.fill(p.get('signer_name', ''))}}}{{{self.fill(p.get('signer_id', ''))}}}")
        # "Mengetahui": tanda tangan pembimbing/koordinator (mis. pernyataan publikasi & embargo, Lampiran 16)
        if p.get("signatures"):
            out.append(f"\\uskCenterLabel{{{self.fill(p.get('acknowledge_label', ''))}}}")
            out.append(self._signatures(p["signatures"]))
        if p.get("note"):
            out.append(f"\\par\\vspace{{1\\uskSpasi}}{{\\footnotesize\\noindent {self.fill(p['note'])}\\par}}")
        if p.get("line_spacing"):
            out.append("\\par\\endgroup")
        out.append("\\clearpage")
        return "\n".join(x for x in out if x) + "\n\n"

    def _part(self, part_id: str, label: str, chapter: bool = False) -> str:
        """Penanda awal bagian (halaman baru) untuk ekspor sebagian; nomor = indeks di self.parts."""
        self.parts.append({"id": part_id, "label": label, **({"chapter": True} if chapter else {})})
        return f"\\uskPart{{{len(self.parts) - 1}}}\n"

    def _toc_entry(self, item: dict, front: bool) -> str:
        t = item.get("toc_title")
        if not t:
            return ""
        return f"\\usk{'Front' if front else 'Back'}TocEntry{{{escape_tex(t)}}}"

    # -- sections -------------------------------------------------------------
    def count(self, node_type: str) -> int:
        from uskcore.document import iter_nodes
        return sum(1 for sec in self.document["sections"]
                   for nd in iter_nodes(sec["content"]["content"]) if nd["type"] == node_type)

    def document_body(self, template: dict, rules: dict) -> str:
        self.rules = rules
        out: list[str] = []
        sections_by_key: dict[str, list[dict]] = {}
        for sec in self.document["sections"]:
            sections_by_key.setdefault(sec["section_key"], []).append(sec)
        n_appendix = sum(len(sections_by_key.get(i["key"], [])) for i in template["structure"]
                         if i.get("render_as") == "appendix")
        counts = {"list_of_figures": self.count("figure"), "list_of_tables": self.count("table"),
                  "list_of_appendices": n_appendix}
        list_titles = {"toc": "lists.toc_title", "list_of_figures": "lists.lof_title",
                       "list_of_tables": "lists.lot_title", "list_of_appendices": "lists.lol_title"}

        main_started = False
        appendix_started = False
        out.append("\\uskFrontMatter\n\n")
        for item in template["structure"]:
            src = item.get("source")
            if item["kind"] == "generated":
                if src in list_titles and counts.get(src, 1) < item.get("min_items", 0):
                    continue
                out.append(f"% page:{item['key']}\n")      # penanda lokasi (peringatan teks keluar batas)
                out.append(self._part(item["key"], item.get("toc_title") or item.get("title")
                                      or PART_LABEL.get(src or "", item["key"].replace("_", " "))))
                if src in ("cover", "title_page"):
                    out.append(self._title_page(item))
                elif src == "approval_page":
                    out.append(self._approval_page(item))
                elif src == "statement":
                    out.append(self._statement(item))
                elif src in list_titles:
                    out.append(f"{GENERATED_MACROS[src]}{{{escape_tex(rules[list_titles[src]])}}}"
                               f"{{{escape_tex(item.get('toc_title') or '')}}}\n\n")
                elif src == "bibliography":
                    title = rules["bibliography.title"]
                    out.append(f"\\uskBackMatter\n\\uskBibliography{{{escape_tex(title)}}}"
                               f"{{{escape_tex(item.get('toc_title') or title)}}}\n\n")
                continue

            for sec in sections_by_key.get(item["key"], []):
                render_as = item["render_as"]
                # Judul bab selalu boleh diganti mahasiswa (judul template = bawaan); bagian lain yang dikunci
                # template memakai judul template.
                if item.get("title_locked") and render_as != "chapter":
                    title = item.get("title") or ""
                else:
                    title = sec.get("title") or item.get("title") or ""
                t = escape_tex(title)
                toc = escape_tex(item.get("toc_title") or "")
                out.append(f"% section:{sec['id']}\n")
                label = title or item.get("toc_title") or item["key"].replace("_", " ")
                if render_as == "chapter":
                    label = f"Bab {sum(1 for p in self.parts if p.get('chapter')) + 1}: {label}"
                elif render_as == "appendix":
                    label = f"Lampiran: {label}"
                out.append(self._part(sec["id"], label, chapter=render_as == "chapter"))
                if render_as == "chapter":
                    if not main_started:
                        out.append("\\uskMainMatter\n\n")
                        main_started = True
                    out.append(f"\\uskChapter{{{t}}}\\label{{chap:{sec['id']}}}\n\n")
                    out.append(self.blocks(sec["content"]["content"]))
                elif render_as == "appendix":
                    if not appendix_started:
                        out.append("\\uskAppendixStart\n" + (self._toc_entry(item, front=False) + "\n\n"))
                        appendix_started = True
                    out.append(f"\\uskAppendix{{{t}}}\n\n")
                    out.append(self.blocks(sec["content"]["content"]))
                elif render_as == "abstract":
                    p = item.get("params", {})
                    kws = self.document["metadata"].get(p.get("keywords_field", ""), []) or []
                    out.append(f"\\uskFrontChapter{{{t}}}{{{toc}}}\n\\begin{{uskAbstract}}\n")
                    out.append(self.blocks(sec["content"]["content"]))
                    if kws:
                        label = self.fill(p.get("keywords_label", ""))
                        if p.get("keywords_label_style") == "bold":
                            label = f"\\textbf{{{label}}}"
                        out.append(f"\\uskKeywords{{{label}}}"
                                   f"{{{escape_tex(', '.join(kws))}}}\n")
                    out.append("\\end{uskAbstract}\n\n")
                else:  # unnumbered_chapter
                    macro = r"\uskBackChapter" if main_started else r"\uskFrontChapter"
                    out.append(f"{macro}{{{t}}}{{{toc}}}\n\n")
                    out.append(self.blocks(sec["content"]["content"]))
                if item.get("hide_page_number"):
                    out.append("\\uskHidePageNumber\n\n")
        return "".join(out)


META_LABEL = {
    "title": "Judul", "title_en": "Judul bahasa Inggris", "author": "Nama penulis", "student_id": "NPM",
    "degree": "Gelar", "study_program": "Program studi", "department": "Jurusan", "faculty": "Fakultas",
    "month": "Bulan", "year": "Tahun", "birth_place_date": "Tempat, tanggal lahir",
    "supervisors.0.name": "Pembimbing 1", "supervisors.0.nip": "NIP pembimbing 1",
    "supervisors.1.name": "Pembimbing 2", "supervisors.1.nip": "NIP pembimbing 2",
    "dean.name": "Nama dekan", "dean.nip": "NIP dekan",
    "program_coordinator.name": "Nama koordinator prodi", "program_coordinator.nip": "NIP koordinator prodi",
    "graduation_date": "Tanggal lulus", "statement_date": "Tanggal pernyataan",
}

PLACEHOLDER = re.compile(r"\{([a-z_]+(?:\.[a-z0-9_]+)*)\}")


def _lookup(meta: dict, path: str) -> str:
    cur: Any = meta
    for part in path.split("."):
        if isinstance(cur, list) and part.isdigit():
            cur = cur[int(part)] if int(part) < len(cur) else None
        elif isinstance(cur, dict):
            cur = cur.get(part)
        else:
            cur = None
        if cur is None:
            return ""
    return str(cur)


def _flatten_rules(template: dict) -> dict[str, Any]:
    return {k: r["value"] for k, r in sorted(template["rules"].items())}


@cache
def _jinja_env(pack_dir: Path) -> Environment:
    # Satu Environment per layout pack: main.tex.j2 cukup dikompilasi sekali per proses worker, bukan tiap render.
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
    env.filters["cm"] = lambda v: to_unit(v, "cm")
    # Ruang tambahan dalam satuan spasi (tidak boleh negatif)
    env.filters["spasi"] = lambda v: Tex(f"{format(round(max(v, 0), 4), 'g')}\\uskSpasi")
    return env


def generate(
    document: dict,
    template: dict,
    references: list[dict],
    asset_dir: Path | None,
    draft: bool = False,
) -> GeneratedSource:
    # Pilihan format dokumen (mis. format prodi, gaya rujukan) diterapkan sebelum apa pun dibaca dari template.
    template, document, _ = for_document(template, document)
    require_valid(document, template, references, asset_dir, draft=draft)
    pack = template["template"]["layout_pack"]["name"]
    required = frozenset(p for s in template["structure"] for p in s.get("requires_metadata", []))
    body = _Body(document, asset_dir, draft=draft, required_meta=required)
    reg = registry()
    rules = _flatten_rules(template)
    body_tex = body.document_body(template, rules)
    manifest = layout_pack_manifest(pack)

    ctx = {
        "rule": rules,
        "paper": reg["catalog"]["paper_sizes"][rules["page.paper_size"]],
        "font": reg["catalog"]["fonts"][rules["typography.font_family"]],
        "meta": document["metadata"],
        "is_dummy": template["template"]["is_dummy"],
        "is_draft": draft,
        "is_unverified": any(r["status"] != "approved" for r in template["rules"].values()),
        "cal": manifest["calibration"],
        "template_code": template["template"]["code"],
        "body": Tex(body_tex),
        "has_bibliography": any(s.get("source") == "bibliography" for s in template["structure"]),
        # ID PDF dari hash konten + konfigurasi -> PDF byte-identik antar render (untuk cache)
        "pdf_id": Tex("<" + hashlib.sha256(
            (body_tex + json.dumps(rules, sort_keys=True) + json.dumps(template["template"]["layout_pack"]))
            .encode("utf-8")).hexdigest()[:32].upper() + ">"),
    }
    main_tex = _jinja_env(layout_pack_dir() / pack).get_template("main.tex.j2").render(ctx)

    cited = sorted({
        rid
        for sec in document["sections"]
        for rid in _cited_ids(sec["content"]["content"])
    })
    bib = references_to_bib([r for r in references if r["id"] in cited])
    files = dict(body.assets)
    for name in manifest.get("support_files", []):
        files[name] = layout_pack_dir() / pack / name
    parts = [{"id": p["id"], "label": p["label"]} for p in body.parts]
    return GeneratedSource(main_tex=main_tex, bib=bib, assets=dict(sorted(files.items())), parts=parts)


def _cited_ids(nodes: Any):
    if isinstance(nodes, list):
        for n in nodes:
            yield from _cited_ids(n)
    elif isinstance(nodes, dict):
        if nodes.get("type") == "citation":
            yield from nodes["attrs"]["reference_ids"]
        if isinstance(nodes.get("content"), list):
            yield from _cited_ids(nodes["content"])
