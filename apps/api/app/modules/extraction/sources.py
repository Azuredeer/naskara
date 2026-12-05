"""Membaca dokumen pedoman yang diunggah: PDF (teks/scan) dan Word .docx.

- PDF: teks per halaman (pypdf) untuk memverifikasi kutipan. Halaman tanpa teks dianggap hasil scan; Claude
  tetap membacanya dari gambar halaman, tetapi kutipannya tidak dapat diverifikasi otomatis.
- .docx: style dibaca langsung dari XML (margin, ukuran kertas, font, ukuran, spasi, indentasi) → aturan dengan
  kepastian tinggi tanpa AI; teksnya juga dikirim ke Claude untuk aturan yang tertulis sebagai kalimat.
Hanya membaca data; tidak ada makro/skrip dokumen yang dijalankan.
"""

import io
import re
import zipfile
from dataclasses import dataclass, field
from typing import Any
from xml.etree import ElementTree as ET

from pypdf import PdfReader

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TWIPS_PER_CM = 566.929
MAX_DOCX_XML = 20 * 1024 * 1024        # cegah "zip bomb"
SCANNED_CHARS_PER_PAGE = 40            # di bawah ini dianggap halaman gambar


class SourceError(ValueError):
    pass


@dataclass
class StyleFact:
    rule_key: str
    value: Any
    evidence: str           # mis. "w:pgMar w:left=1985 (3,5 cm)" — ditampilkan sebagai kutipan sumber


@dataclass
class SourceDoc:
    index: int              # urutan berkas dalam satu impor (dirujuk model sebagai source_file_index)
    filename: str
    kind: str               # guideline_pdf | template_pdf | template_docx
    mime_type: str
    pages: list[str] = field(default_factory=list)   # teks per halaman (PDF) atau satu "halaman" (docx)
    scanned_pages: list[int] = field(default_factory=list)
    style_facts: list[StyleFact] = field(default_factory=list)
    docx_text: str = ""

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def mostly_scanned(self) -> bool:
        return bool(self.pages) and len(self.scanned_pages) >= 0.5 * len(self.pages)


def read_pdf(data: bytes) -> tuple[list[str], list[int]]:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise SourceError("PDF terkunci kata sandi; unggah versi tanpa kata sandi.")
        pages = [(p.extract_text() or "") for p in reader.pages]
    except SourceError:
        raise
    except Exception as e:  # noqa: BLE001 - PDF rusak/tidak didukung
        raise SourceError(f"PDF tidak dapat dibaca: {type(e).__name__}") from e
    scanned = [i + 1 for i, t in enumerate(pages) if len(t.strip()) < SCANNED_CHARS_PER_PAGE]
    return pages, scanned


def _xml(z: zipfile.ZipFile, name: str) -> ET.Element | None:
    try:
        info = z.getinfo(name)
    except KeyError:
        return None
    if info.file_size > MAX_DOCX_XML:
        raise SourceError("Berkas Word terlalu besar untuk dibaca.")
    raw = z.read(info)
    # DOCX sah tidak memakai DTD. Menolak DOCTYPE menutup serangan entitas XML (billion laughs / XXE);
    # ElementTree juga tidak me-resolve entitas eksternal.
    if b"<!DOCTYPE" in raw[:4096].upper() or b"<!ENTITY" in raw.upper():
        raise SourceError("Berkas Word berisi struktur XML yang tidak diizinkan.")
    return ET.fromstring(raw)  # noqa: S314 - DTD/entitas ditolak di atas


def _cm(twips: str | None) -> float | None:
    try:
        return round(int(twips) / TWIPS_PER_CM, 2) if twips is not None else None
    except ValueError:
        return None


def _paper(w_twips: int, h_twips: int) -> str | None:
    w, h = sorted((w_twips / TWIPS_PER_CM, h_twips / TWIPS_PER_CM))
    for name, (pw, ph) in {"A4": (21.0, 29.7), "letter": (21.59, 27.94), "F4": (21.5, 33.0)}.items():
        if abs(w - pw) < 0.3 and abs(h - ph) < 0.3:
            return name
    return None


FONT_MAP = {"times new roman": "TeX Gyre Termes", "times": "TeX Gyre Termes", "arial": "TeX Gyre Heros",
            "helvetica": "TeX Gyre Heros", "calibri": "TeX Gyre Heros", "palatino linotype": "TeX Gyre Pagella",
            "book antiqua": "TeX Gyre Pagella", "palatino": "TeX Gyre Pagella"}


def read_docx(data: bytes) -> tuple[list[StyleFact], str]:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise SourceError("Berkas .docx rusak atau bukan dokumen Word.") from e
    doc = _xml(z, "word/document.xml")
    if doc is None:
        raise SourceError("Berkas .docx tidak berisi dokumen Word.")
    styles = _xml(z, "word/styles.xml")
    facts: list[StyleFact] = []

    # Elemen ET tanpa anak bernilai False: jangan pakai `or` untuk memilih elemen.
    sect = doc.find(f".//{W}body/{W}sectPr")
    if sect is None:
        sect = doc.find(f".//{W}sectPr")
    if sect is not None:
        mar = sect.find(f"{W}pgMar")
        if mar is not None:
            for side in ("top", "bottom", "left", "right"):
                cm = _cm(mar.get(f"{W}{side}"))
                if cm is not None and cm > 0:
                    facts.append(StyleFact(f"page.margin_{side}", {"amount": cm, "unit": "cm"},
                                           f"Pengaturan halaman Word: margin {side} {cm} cm"))
        size = sect.find(f"{W}pgSz")
        if size is not None and size.get(f"{W}w") and size.get(f"{W}h"):
            w, h = int(size.get(f"{W}w")), int(size.get(f"{W}h"))
            paper = _paper(w, h)
            if paper:
                facts.append(StyleFact("page.paper_size", paper, f"Pengaturan halaman Word: kertas {paper}"))
            facts.append(StyleFact("page.orientation", "landscape" if w > h else "portrait",
                                   "Pengaturan halaman Word: orientasi"))

    # Style "Normal" (atau default dokumen) menentukan font, ukuran, spasi, indentasi isi.
    if styles is not None:
        normal = next((s for s in styles.findall(f"{W}style")
                       if s.get(f"{W}type") == "paragraph" and s.get(f"{W}default") == "1"), None)
        defaults = styles.find(f"{W}docDefaults")
        for scope_el, label in ((defaults, "default dokumen"), (normal, "style Normal")):
            if scope_el is None:
                continue
            fonts = scope_el.find(f".//{W}rFonts")
            if fonts is not None and fonts.get(f"{W}ascii"):
                name = fonts.get(f"{W}ascii")
                mapped = FONT_MAP.get(name.lower())
                if mapped:
                    facts.append(StyleFact("typography.font_family", mapped, f"Word {label}: font {name}"))
            sz = scope_el.find(f".//{W}rPr/{W}sz")
            if sz is not None and sz.get(f"{W}val", "").isdigit():
                pt = int(sz.get(f"{W}val")) / 2
                facts.append(StyleFact("typography.font_size", {"amount": pt, "unit": "pt"},
                                       f"Word {label}: ukuran huruf {pt:g} pt"))
            spacing = scope_el.find(f".//{W}pPr/{W}spacing")
            if spacing is not None and spacing.get(f"{W}line") and spacing.get(f"{W}lineRule", "auto") == "auto":
                lines = round(int(spacing.get(f"{W}line")) / 240, 2)   # 240 = satu spasi
                facts.append(StyleFact("typography.line_spacing", lines, f"Word {label}: spasi {lines:g}"))
            if spacing is not None and spacing.get(f"{W}after", "").isdigit():
                pt = int(spacing.get(f"{W}after")) / 20
                facts.append(StyleFact("paragraph.space_after", {"amount": pt, "unit": "pt"},
                                       f"Word {label}: spasi setelah paragraf {pt:g} pt"))
            ind = scope_el.find(f".//{W}pPr/{W}ind")
            if ind is not None and ind.get(f"{W}firstLine"):
                cm = _cm(ind.get(f"{W}firstLine"))
                if cm is not None:
                    facts.append(StyleFact("paragraph.first_line_indent", {"amount": cm, "unit": "cm"},
                                           f"Word {label}: indentasi baris pertama {cm} cm"))
            jc = scope_el.find(f".//{W}pPr/{W}jc")
            if jc is not None and jc.get(f"{W}val") in ("both", "left", "start"):
                facts.append(StyleFact("paragraph.alignment", "justify" if jc.get(f"{W}val") == "both" else "left",
                                       f"Word {label}: perataan {jc.get(f'{W}val')}"))

    # Fakta yang lebih spesifik (style Normal) menimpa default dokumen untuk kunci yang sama.
    merged: dict[str, StyleFact] = {}
    for f in facts:
        merged[f.rule_key] = f
    return list(merged.values()), docx_text(doc)


def docx_text(doc: ET.Element, limit: int = 400_000) -> str:
    """Teks paragraf (dan sel tabel) berurutan; nama style ditulis agar judul/heading terbaca."""
    out: list[str] = []
    for p in doc.iter(f"{W}p"):
        style = p.find(f"{W}pPr/{W}pStyle")
        text = "".join(t.text or "" for t in p.iter(f"{W}t")).strip()
        if text:
            prefix = f"[{style.get(f'{W}val')}] " if style is not None else ""
            out.append(prefix + text)
    s = "\n".join(out)
    return s[:limit]


def load(index: int, filename: str, kind: str, mime_type: str, data: bytes) -> SourceDoc:
    doc = SourceDoc(index=index, filename=filename, kind=kind, mime_type=mime_type)
    if mime_type == "application/pdf":
        doc.pages, doc.scanned_pages = read_pdf(data)
    elif mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        doc.style_facts, doc.docx_text = read_docx(data)
        doc.pages = [doc.docx_text]
    else:
        raise SourceError(f"Jenis berkas {mime_type} tidak didukung (PDF atau .docx).")
    return doc


def normalize(s: str) -> str:
    """Untuk mencocokkan kutipan: huruf kecil, tanpa tanda hubung pemenggalan, spasi tunggal, kutip seragam."""
    s = s.replace("­", "").replace("-\n", "").replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().lower()
