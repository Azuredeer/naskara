"""Usulan struktur template dari contoh PDF (TA yang sudah diterima, atau PDF template resmi fakultas).

Tanpa AI: teks PDF dibaca per halaman (pypdf), lalu
1. bila ada halaman DAFTAR ISI, setiap barisnya dikenali (Abstrak, Kata Pengantar, BAB I …, 1.1 …, Daftar Pustaka,
   Lampiran, …), atau
2. bila tidak ada, judul di bagian atas tiap halaman yang dipakai.

Setiap bagian dibangun dari katalog bagian (catalog.py) sehingga strukturnya selalu valid; judul bab dan subbab
diambil dari PDF. Nilai format (margin, huruf, spasi, …) TIDAK diambil dari sini: tetap dari pedoman resmi.
Hasilnya usulan yang ditinjau admin di editor struktur sebelum disimpan.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from typing import Any

from app.modules.templates import catalog

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10,
         "XI": 11, "XII": 12}

# (jenis katalog, pola teks yang sudah dinormalkan). Urutan penting: pola lebih khusus lebih dulu.
KEYWORDS: list[tuple[str, re.Pattern[str]]] = [
    ("cover", re.compile(r"^(halaman )?sampul( luar)?$")),
    ("title_page", re.compile(r"^(halaman|lembar) judul$")),
    ("approval_page", re.compile(r"^(halaman|lembar|lembaran) (pengesahan|persetujuan)( \w+)*$|^pengesahan$")),
    ("statement", re.compile(r"^(surat |lembar |halaman )?pernyataan( .*)?$")),
    ("declaration", re.compile(r"^(halaman )?(deklarasi|persembahan)$")),
    ("abstract_id", re.compile(r"^abstrak$|^intisari$|^ringkasan$")),
    ("abstract_en", re.compile(r"^abstract$")),
    ("foreword", re.compile(r"^kata pengantar$|^prakata$")),
    ("toc", re.compile(r"^daftar isi$")),
    ("lot", re.compile(r"^daftar tabel$")),
    ("lof", re.compile(r"^daftar gambar$")),
    ("loa", re.compile(r"^daftar lampiran$")),
    ("bibliography", re.compile(r"^daftar (pustaka|kepustakaan|referensi|rujukan|bacaan)$|^(referensi|bibliografi)$")),
    ("glossary", re.compile(r"^daftar istilah$|^glosarium$")),
    ("biodata", re.compile(r"^(daftar )?riwayat hidup( penulis)?$|^biodata( penulis)?$")),
    ("appendix", re.compile(r"^lampiran\b.*$")),
]
CHAPTER = re.compile(r"^BAB\s+([IVXL]+|\d+)\b[\s.:-]*(.*)$", re.IGNORECASE)
SUBHEADING = re.compile(r"^(\d+)\.(\d+)\.?\s*([^\d\s.].*)$")
ANNOTATION = re.compile(r"^lampiran\s+\d+[a-z]?\.\s", re.IGNORECASE)  # keterangan di template resmi
CAPTION = re.compile(r"^(tabel|gambar|grafik|diagram)\s+\d", re.IGNORECASE)
LIST_TITLES = {"daftar tabel", "daftar gambar", "daftar lampiran", "daftar singkatan", "daftar simbol",
               "daftar lambang", "daftar istilah"}
DEEPER = re.compile(r"^\d+\.\d+\.\d+")
# Nomor halaman romawi di daftar isi berhuruf kecil (i, ii); romawi kapital adalah nomor BAB, bukan halaman.
TRAILING_PAGE = re.compile(r"[\s.…·_]*\s*(?:[ivxlcdm]+|\d+)\s*$")
LEADER = re.compile(r"(?:\s*[.…·_]\s*){3,}")
PARENTHETICAL = re.compile(r"\s*\((?:jika|bila|apabila|kalau) ada\)|\s*\(disesuaikan[^)]*\)|\s*\(opsional\)",
                           re.IGNORECASE)
MAX_LINE = 160


@dataclass
class Finding:
    type: str | None        # jenis katalog, None = tidak dikenali
    text: str               # teks seperti di PDF
    page_label: str = ""    # nomor halaman di daftar isi (i, ii, 1, …)
    headings: list[str] = field(default_factory=list)


@dataclass
class Proposal:
    source: str                         # "toc" | "headings" | "none"
    toc_page: int | None
    findings: list[Finding]
    structure: list[dict[str, Any]]
    notes: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {"source": self.source, "toc_page": self.toc_page, "structure": self.structure, "notes": self.notes,
                "findings": [f.__dict__ for f in self.findings]}


def _norm(s: str) -> str:
    s = PARENTHETICAL.sub("", s)
    return re.sub(r"\s+", " ", s).strip(" .:-").lower()


def _clean_title(s: str) -> str:
    s = PARENTHETICAL.sub("", s)
    return re.sub(r"\s+", " ", s).strip(" .:-")


def _split_page(line: str) -> tuple[str, str, bool]:
    """'Kata Pengantar ........ vii' -> ('Kata Pengantar', 'vii', True). Ketiga: baris berpemandu titik/nomor."""
    raw = line.rstrip()
    has_leader = bool(LEADER.search(raw))
    m = TRAILING_PAGE.search(raw)
    page = ""
    if m and (has_leader or re.search(r"\s(?:[ivxlcdm]+|\d+)\s*$", raw)):
        page = m.group(0).strip(" .…·_")
        raw = raw[: m.start()]
    text = LEADER.sub(" ", raw)
    return re.sub(r"\s+", " ", text).strip(), page, has_leader or bool(page)


def classify(text: str) -> str | None:
    n = _norm(text)
    for kind, pat in KEYWORDS:
        if pat.match(n):
            return kind
    return None


def _toc_pages(pages: list[str]) -> list[int]:
    """Halaman daftar isi (judul DAFTAR ISI di bagian atas) dan lanjutannya."""
    start = next((i for i, t in enumerate(pages)
                  if any(_norm(line) == "daftar isi" for line in t.splitlines()[:6])), None)
    if start is None:
        return []
    out = [start]
    for j in range(start + 1, min(start + 4, len(pages))):
        lines = [ln for ln in pages[j].splitlines() if ln.strip()]
        # halaman berikut yang diawali judul daftar lain (DAFTAR TABEL, …) bukan lanjutan daftar isi
        if not lines or any(_norm(ln) in LIST_TITLES for ln in lines[:6]):
            break
        if sum(1 for ln in lines if LEADER.search(ln)) < 3:
            break
        out.append(j)
    return out


def _toc_lines(pages: list[str], toc: list[int]) -> list[str]:
    """Baris daftar isi, mulai SETELAH judul DAFTAR ISI (template resmi sering punya keterangan di atasnya)."""
    lines: list[str] = []
    for n, i in enumerate(toc):
        page_lines = pages[i].splitlines()
        if n == 0:
            at = next((k for k, ln in enumerate(page_lines) if _norm(ln) == "daftar isi"), -1)
            page_lines = page_lines[at + 1:]
        lines.extend(page_lines)
    return lines


def _parse_lines(lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    chapter: Finding | None = None
    pending_chapter_title = False
    last_sub_open = False   # entri terakhir belum bernomor halaman (judul terpotong ke baris berikut)
    deeper_open = False     # entri terbuka itu subsubbab: lanjutannya diabaikan
    for raw in lines:
        if not raw.strip() or len(raw) > MAX_LINE * 2:
            continue
        text, page, _ = _split_page(raw)
        if not text or _norm(text) in {"halaman", "page", "daftar isi"} and not findings:
            continue
        if pending_chapter_title and chapter is not None and not CHAPTER.match(text) and not SUBHEADING.match(text):
            chapter.text = f"{chapter.text} {text}".strip()
            chapter.page_label = chapter.page_label or page
            pending_chapter_title = False
            continue
        pending_chapter_title = False
        m = CHAPTER.match(text)
        if m:
            chapter = Finding("chapter", f"BAB {m.group(1).upper()} {m.group(2)}".strip(), page)
            findings.append(chapter)
            pending_chapter_title = not _clean_title(m.group(2))
            last_sub_open = False
            continue
        if CAPTION.match(text):
            last_sub_open = False
            continue
        if DEEPER.match(text):
            last_sub_open, deeper_open = not page, True
            continue
        s = SUBHEADING.match(text)
        if s and chapter is not None:
            chapter.headings.append(_clean_title(s.group(3)))
            last_sub_open, deeper_open = not page, False
            continue
        kind = classify(text)
        if kind is not None:
            findings.append(Finding(kind, _clean_title(text), page))
            chapter = None if kind != "appendix" else chapter
            last_sub_open = False
            continue
        if last_sub_open:
            if not deeper_open and chapter is not None and chapter.headings:
                chapter.headings[-1] = f"{chapter.headings[-1]} {_clean_title(text)}"
            last_sub_open = not page
            continue
        if page and len(text) <= 80 and not text.endswith("."):
            findings.append(Finding(None, _clean_title(text), page))
    return findings


def _scan_headings(pages: list[str]) -> list[Finding]:
    """Tanpa daftar isi: judul di 4 baris teratas tiap halaman."""
    lines: list[str] = []
    for t in pages:
        # 6 baris teratas, tanpa nomor halaman dan keterangan template ("Lampiran 13. Format Daftar Isi")
        top = [ln.strip() for ln in t.splitlines()
               if ln.strip() and not ln.strip().isdigit() and not ANNOTATION.match(ln.strip())][:4]
        for i, ln in enumerate(top):
            if len(ln) > 80:
                continue
            ch = CHAPTER.match(ln)
            if ch:
                nxt = top[i + 1] if i + 1 < len(top) else ""
                lines.append(f"{ln} {nxt}" if not ch.group(2).strip() and nxt else ln)
                break
            if classify(ln):
                lines.append(ln)
                break
        for ln in t.splitlines():
            if SUBHEADING.match(ln.strip()) and len(ln.strip()) <= 90 and not ln.strip().endswith("."):
                lines.append(ln.strip())
    found = _parse_lines(lines)
    # buang duplikat berurutan (judul yang muncul di beberapa halaman, mis. LAMPIRAN)
    out: list[Finding] = []
    for f in found:
        if out and out[-1].type == f.type and f.type not in ("chapter", None) and _norm(out[-1].text) == _norm(f.text):
            continue
        out.append(f)
    return out


def _build(findings: list[Finding], include_headings: bool) -> tuple[list[dict[str, Any]], list[str]]:
    entries = {e["type"]: e for e in catalog.catalog()}
    structure: list[dict[str, Any]] = []
    keys: set[str] = set()
    notes: list[str] = []
    chapter_no = 0
    statement_no = 0

    def add(item: dict[str, Any]) -> None:
        keys.add(item["key"])
        structure.append(item)

    for f in findings:
        if f.type is None:
            notes.append(f"Tidak dikenali, tambahkan manual bila perlu: \"{f.text}\"")
            continue
        if f.type == "chapter":
            chapter_no += 1
            item = copy.deepcopy(entries["chapter"]["item"])
            item["key"] = f"chapter_{chapter_no}"
            m = CHAPTER.match(f.text)
            title = _clean_title(m.group(2) if m else f.text).upper()
            item["title"] = title or f"BAB {chapter_no}"
            if include_headings and f.headings:
                item["default_headings"] = [h for h in f.headings if h][:20]
            add(item)
            continue
        if f.type == "statement":
            statement_no += 1
            item = copy.deepcopy(entries["statement"]["item"])
            if statement_no > 1:
                item["key"] = f"statement_{statement_no}"
            item["title"] = _clean_title(f.text).upper()
            item["toc_title"] = _clean_title(f.text)
            if item["key"] in keys:
                continue
            add(item)
            continue
        entry = entries.get(f.type)
        if entry is None:
            continue
        item = copy.deepcopy(entry["item"])
        if item["key"] in keys:
            continue  # mis. LAMPIRAN 1, LAMPIRAN 2: satu bagian lampiran yang dapat diulang
        if f.type in ("bibliography", "glossary"):
            item["toc_title"] = _clean_title(f.text).upper()
            if item.get("title"):
                item["title"] = _clean_title(f.text).upper()
        add(item)

    if "title_page" not in keys:
        structure.insert(0, copy.deepcopy(entries["title_page"]["item"]))
        notes.append("Halaman judul tidak ditemukan di PDF; ditambahkan di awal karena wajib.")
    if chapter_no == 0:
        notes.append("Tidak ada BAB yang dikenali. Tambahkan bab lewat \"Tambah bagian\".")
    return structure, notes


def propose(pages: list[str], *, include_headings: bool = True) -> Proposal:
    toc = _toc_pages(pages)
    if toc:
        findings = _parse_lines(_toc_lines(pages, toc))
        if sum(1 for f in findings if f.type) >= 3:
            structure, notes = _build(findings, include_headings)
            return Proposal("toc", toc[0] + 1, findings, structure, notes)
    findings = _scan_headings(pages)
    if not any(f.type for f in findings):
        return Proposal("none", None, [], [], ["Tidak ada daftar isi atau judul bagian yang terbaca. Bila PDF hasil "
                                               "pindaian (gambar), gunakan PDF yang teksnya dapat dipilih."])
    structure, notes = _build(findings, include_headings)
    return Proposal("headings", None, findings, structure, notes)
