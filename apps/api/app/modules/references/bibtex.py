"""Parser BibTeX (ekspor Mendeley/Zotero/JabRef/Google Scholar) → ReferenceIn.

Ditulis sendiri (tanpa dependensi) dan hanya membaca data: tidak ada makro LaTeX yang dieksekusi. Didukung:
@type{key, field = {..} | ".." | angka | @string, ...}, @string, gabungan dengan '#', kurung kurawal bersarang,
@comment/@preamble diabaikan, aksen LaTeX umum (\\'e, {\\"o}, \\c{c}, ...), dan penulis "Keluarga, Nama" /
"Nama Keluarga" / "{Organisasi}". Hasil selalu divalidasi ulang oleh ReferenceIn + reference.schema.json.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from typing import Any

MAX_INPUT_CHARS = 2_000_000
MAX_ENTRIES = 1000

MONTHS = {m: str(i) for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

# Jenis BibTeX/biblatex → jenis pustaka aplikasi.
TYPE_MAP = {
    "article": "article",
    "book": "book", "inbook": "book", "incollection": "book", "booklet": "book",
    "inproceedings": "inproceedings", "conference": "inproceedings", "proceedings": "inproceedings",
    "phdthesis": "thesis", "mastersthesis": "thesis", "thesis": "thesis",
    "techreport": "report", "report": "report", "manual": "report",
    "online": "online", "electronic": "online", "www": "online", "webpage": "online",
}

ACCENTS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303", "=": "\u0304",
           ".": "\u0307", "u": "\u0306", "v": "\u030c", "H": "\u030b", "c": "\u0327", "k": "\u0328", "r": "\u030a"}
SYMBOLS = {"ss": "ß", "o": "ø", "O": "Ø", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ", "aa": "å", "AA": "Å",
           "l": "ł", "L": "Ł", "i": "ı", "j": "ȷ", "&": "&", "%": "%", "$": "$", "#": "#", "_": "_", "{": "{",
           "}": "}", "textendash": "–", "textemdash": "—", "textquoteright": "’", "textquoteleft": "‘", "S": "§"}


class BibtexError(ValueError):
    pass


@dataclass
class RawEntry:
    type: str
    key: str
    fields: dict[str, str]
    line: int


@dataclass
class ParsedEntry:
    key: str
    line: int
    bibtex_type: str
    reference: dict[str, Any] | None = None   # bentuk ReferenceIn (belum disimpan)
    errors: list[str] = field(default_factory=list)     # entri tidak dapat diimpor
    warnings: list[str] = field(default_factory=list)   # diimpor, tetapi ada data yang dikosongkan


# --- tahap 1: struktur ---------------------------------------------------------------------------

class _Reader:
    def __init__(self, text: str) -> None:
        self.s = text
        self.i = 0
        self.strings: dict[str, str] = dict(MONTHS)

    def line(self, pos: int | None = None) -> int:
        return self.s.count("\n", 0, self.i if pos is None else pos) + 1

    def ws(self) -> None:
        while self.i < len(self.s) and self.s[self.i].isspace():
            self.i += 1

    def peek(self) -> str:
        return self.s[self.i] if self.i < len(self.s) else ""

    def expect(self, ch: str) -> None:
        self.ws()
        if self.peek() != ch:
            raise BibtexError(f"baris {self.line()}: diharapkan '{ch}'")
        self.i += 1

    def ident(self) -> str:
        self.ws()
        m = re.compile(r"[^\s,={}()\"#%'~]+").match(self.s, self.i)
        if not m:
            raise BibtexError(f"baris {self.line()}: nama tidak valid")
        self.i = m.end()
        return m.group(0)

    def braced(self) -> str:
        """Isi {...} dengan kurung bersarang; kurung luar dibuang, kurung dalam dipertahankan."""
        start, depth = self.i, 0
        while self.i < len(self.s):
            ch = self.s[self.i]
            if ch == "\\":
                self.i += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    self.i += 1
                    return self.s[start + 1:self.i - 1]
            self.i += 1
        raise BibtexError(f"baris {self.line(start)}: kurung kurawal tidak ditutup")

    def quoted(self) -> str:
        start, depth = self.i, 0
        self.i += 1
        while self.i < len(self.s):
            ch = self.s[self.i]
            if ch == "\\":
                self.i += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            elif ch == '"' and depth == 0:
                self.i += 1
                return self.s[start + 1:self.i - 1]
            self.i += 1
        raise BibtexError(f"baris {self.line(start)}: tanda kutip tidak ditutup")

    def value(self) -> str:
        parts = []
        while True:
            self.ws()
            ch = self.peek()
            if ch == "{":
                parts.append(self.braced())
            elif ch == '"':
                parts.append(self.quoted())
            elif ch.isdigit():
                m = re.compile(r"\d+").match(self.s, self.i)
                assert m
                self.i = m.end()
                parts.append(m.group(0))
            else:
                name = self.ident().lower()
                parts.append(self.strings.get(name, name))
            self.ws()
            if self.peek() == "#":
                self.i += 1
                continue
            return "".join(parts)

    def entries(self) -> list[RawEntry]:
        out: list[RawEntry] = []
        while True:
            at = self.s.find("@", self.i)
            if at < 0:
                return out
            self.i = at + 1
            kind = self.ident().lower()
            self.ws()
            close = {"{": "}", "(": ")"}.get(self.peek())
            if close is None:
                continue  # '@' di dalam teks bebas (mis. email di komentar)
            if kind in ("comment", "preamble"):
                if self.peek() == "{":
                    self.braced()
                continue
            self.i += 1
            if kind == "string":
                name = self.ident().lower()
                self.expect("=")
                self.strings[name] = self.value()
                self.expect(close)
                continue
            line = self.line(at)
            key = self.ident()
            fields: dict[str, str] = {}
            while True:
                self.ws()
                if self.peek() == ",":
                    self.i += 1
                    self.ws()
                if self.peek() == close:
                    self.i += 1
                    break
                if not self.peek():
                    raise BibtexError(f"baris {line}: entri '{key}' tidak ditutup")
                name = self.ident().lower()
                self.expect("=")
                fields[name] = self.value()
            out.append(RawEntry(kind, key, fields, line))
            if len(out) > MAX_ENTRIES:
                raise BibtexError(f"lebih dari {MAX_ENTRIES} entri; pecah berkasnya")


# --- tahap 2: teks LaTeX → Unicode ---------------------------------------------------------------

_CMD = re.compile(r"\\([a-zA-Z]+|.)\s*")


def latex_to_text(s: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\":
            m = _CMD.match(s, i)
            assert m
            cmd = m.group(1)
            i = m.end()
            if cmd in ACCENTS:
                # argumen: {x}, {\i}, atau satu huruf
                if i < len(s) and s[i] == "{":
                    end = _match_brace(s, i)
                    arg = latex_to_text(s[i + 1:end])
                    i = end + 1
                else:
                    arg, i = (s[i], i + 1) if i < len(s) else ("", i)
                arg = {"ı": "i", "ȷ": "j"}.get(arg, arg)
                out.append(unicodedata.normalize("NFC", (arg[:1] + ACCENTS[cmd] + arg[1:]) if arg else ""))
            elif cmd in SYMBOLS:
                out.append(SYMBOLS[cmd])
            # Perintah lain (\emph, \textbf, \url, ...) dibuang; isi argumennya dalam {} tetap ditampilkan.
            continue
        if ch in "{}":
            i += 1
            continue
        if ch == "~":
            out.append(" ")
        elif s.startswith("---", i):
            out.append("—")
            i += 3
            continue
        elif s.startswith("--", i):
            out.append("–")
            i += 2
            continue
        else:
            out.append(ch)
        i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()


def _match_brace(s: str, i: int) -> int:
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return j
    return len(s) - 1


def _split_top(s: str, sep_re: str) -> list[str]:
    """Pisah pada pemisah di luar kurung kurawal."""
    parts, depth, last = [], 0, 0
    for m in re.finditer(r"[{}]|" + sep_re, s):
        tok = m.group(0)
        if tok == "{":
            depth += 1
        elif tok == "}":
            depth -= 1
        elif depth == 0:
            parts.append(s[last:m.start()])
            last = m.end()
    parts.append(s[last:])
    return [p.strip() for p in parts if p.strip()]


def parse_authors(raw: str) -> list[dict[str, str]]:
    authors = []
    for name in _split_top(raw, r"\s+and\s+"):
        if name.lower() == "others":
            continue  # "et al." di BibTeX; tidak ada nama yang bisa disimpan
        if name.startswith("{") and _match_brace(name, 0) == len(name) - 1:
            authors.append({"organization": latex_to_text(name)[:200]})
            continue
        parts = _split_top(name, ",")
        if len(parts) >= 2:  # "Keluarga, Nama" atau "Keluarga, Jr, Nama"
            family, given = parts[0], parts[-1]
        else:
            words = _split_top(name, r"\s+")
            if len(words) == 1:
                family, given = words[0], ""
            else:
                # partikel huruf kecil (van, de, der, von, bin) ikut nama keluarga
                k = len(words) - 1
                while k > 1 and words[k - 1][:1].islower():
                    k -= 1
                family, given = " ".join(words[k:]), " ".join(words[:k])
        a = {"family": latex_to_text(family)[:100]}
        if given.strip():
            a["given"] = latex_to_text(given)[:100]
        authors.append(a)
    return authors


# --- tahap 3: pemetaan ke ReferenceIn ------------------------------------------------------------

def _clean_doi(v: str) -> str | None:
    v = latex_to_text(v).strip()
    v = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", v, flags=re.I)
    return v or None


def _pages(v: str) -> str | None:
    v = latex_to_text(v).replace("–", "-").replace("—", "-").replace(" ", "")
    m = re.fullmatch(r"(\d{1,6})(?:-+(\d{1,6}))?", v)
    if not m:
        return None  # mis. "e1234" atau "xii": tidak sesuai pola halaman; dilaporkan sebagai peringatan
    return f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)


def _year(f: dict[str, str]) -> int | None:
    for k in ("year", "date"):
        m = re.search(r"\b(1\d{3}|2[01]\d{2})\b", latex_to_text(f.get(k, "")))
        if m:
            return int(m.group(1))
    return None


def to_reference(e: RawEntry) -> ParsedEntry:
    p = ParsedEntry(key=e.key, line=e.line, bibtex_type=e.type)
    f = e.fields
    kind = TYPE_MAP.get(e.type)
    if kind is None and e.type == "misc":
        kind = "online" if f.get("url") or f.get("howpublished", "").startswith("\\url") else None
    if kind is None:
        p.errors.append(f"jenis @{e.type} belum didukung (didukung: artikel, buku, prosiding, skripsi/tesis, "
                        "laporan, sumber daring)")
        return p
    authors = parse_authors(f.get("author") or f.get("editor") or "")
    if not authors and f.get("organization"):
        authors = [{"organization": latex_to_text(f["organization"])[:200]}]
    year = _year(f)
    title = latex_to_text(f.get("title", ""))
    if not title:
        p.errors.append("judul kosong")
    if not authors:
        p.errors.append("penulis kosong")
    if year is None:
        p.errors.append("tahun tidak ditemukan")

    container = f.get("journal") or f.get("journaltitle") or f.get("booktitle")
    if kind == "book" and e.type in ("inbook", "incollection"):
        container = f.get("booktitle")
    publisher = f.get("publisher") or f.get("school") or f.get("institution") or f.get("organization")
    url = latex_to_text(f.get("url", "")) or None
    if not url and "howpublished" in f:
        m = re.search(r"https?://\S+", f["howpublished"].replace("\\url{", "").replace("}", " "))
        url = m.group(0) if m else None
    accessed = None
    for k in ("urldate", "accessed", "urlaccessdate"):
        m = re.search(r"(\d{4})-(\d{2})-(\d{2})", f.get(k, ""))
        if m:
            try:
                accessed = date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
            except ValueError:
                pass
            break
    pages = _pages(f["pages"]) if f.get("pages") else None
    if f.get("pages") and pages is None:
        p.warnings.append(f"halaman '{latex_to_text(f['pages'])}' tidak dikenali; dikosongkan")

    ref: dict[str, Any] = {
        "type": kind, "title": title[:500], "authors": authors[:50], "year": year,
        "container_title": latex_to_text(container)[:300] if container else None,
        "publisher": latex_to_text(publisher)[:300] if publisher else None,
        "volume": latex_to_text(f.get("volume", ""))[:20] or None,
        "issue": latex_to_text(f.get("number") or f.get("issue") or "")[:20] or None,
        "pages": pages,
        "doi": _clean_doi(f["doi"]) if f.get("doi") else None,
        "url": url[:500] if url else None,
        "accessed_on": accessed,
    }
    p.reference = ref
    return p


def parse(text: str) -> list[ParsedEntry]:
    if len(text) > MAX_INPUT_CHARS:
        raise BibtexError("berkas terlalu besar (maksimal 2 MB)")
    return [to_reference(e) for e in _Reader(text).entries()]
