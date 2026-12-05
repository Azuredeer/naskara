"""Cari metadata referensi dari DOI lewat Crossref REST API (https://api.crossref.org).

Yang dikirim ke Crossref hanya DOI. Tidak ada data pengguna; User-Agent generik. Kontak "polite pool"
(CROSSREF_MAILTO) hanya dikirim bila operator mengisinya sendiri.
"""

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from typing import Any

from app.core.config import Settings
from app.core.errors import AppError, NotFound

DOI_RE = re.compile(r"^10\.[0-9]{4,9}/[-._;()/:A-Za-z0-9]{1,200}$")

TYPE_MAP = {
    "journal-article": "article",
    "book": "book", "monograph": "book", "edited-book": "book", "reference-book": "book", "book-chapter": "book",
    "proceedings-article": "inproceedings",
    "dissertation": "thesis",
    "report": "report", "report-component": "report",
    "posted-content": "online", "dataset": "online",
}


def normalize_doi(raw: str) -> str:
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", raw.strip(), flags=re.I)
    if not DOI_RE.fullmatch(doi):
        raise AppError("Format DOI tidak valid. Contoh: 10.1000/xyz123", code="invalid_doi", status_code=422)
    return doi


def _fetch(settings: Settings, doi: str) -> dict[str, Any]:
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/:;()")
    ua = "USK-Academic-Writer/1.0 (reference lookup)"
    if settings.crossref_mailto:
        ua += f" mailto:{settings.crossref_mailto}"
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=settings.crossref_timeout_s) as res:  # noqa: S310 (URL tetap)
            return json.loads(res.read(2_000_000))["message"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise NotFound("DOI tidak ditemukan di Crossref. Periksa kembali, atau isi data secara manual.",
                           code="doi_not_found") from e
        raise _unavailable() from e
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as e:
        raise _unavailable() from e


def _unavailable() -> AppError:
    return AppError("Layanan pencarian DOI sedang tidak dapat dihubungi. Coba lagi nanti atau isi data secara manual.",
                    code="doi_lookup_unavailable", status_code=502)


def _text(v: Any) -> str | None:
    if isinstance(v, list):
        v = v[0] if v else None
    if not isinstance(v, str):
        return None
    v = re.sub(r"<[^>]+>", "", v)  # Crossref kadang menyertakan markup JATS (<i>, <sub>)
    return re.sub(r"\s+", " ", v).strip() or None


def to_reference(m: dict[str, Any], doi: str) -> dict[str, Any]:
    kind = TYPE_MAP.get(m.get("type", ""), "article")
    authors: list[dict[str, str]] = []
    for a in (m.get("author") or m.get("editor") or [])[:50]:
        if a.get("family"):
            person = {"family": a["family"][:100]}
            if a.get("given"):
                person["given"] = a["given"][:100]
            authors.append(person)
        elif a.get("name"):
            authors.append({"organization": a["name"][:200]})
    year = None
    for k in ("published-print", "published-online", "issued", "created"):
        parts = (m.get(k) or {}).get("date-parts") or [[None]]
        if parts and parts[0] and parts[0][0]:
            year = int(parts[0][0])
            break
    pages = _text(m.get("page"))
    if pages and not re.fullmatch(r"\d{1,6}(-{1,2}\d{1,6})?", pages):
        pages = None
    container = _text(m.get("container-title"))
    if kind == "book" and m.get("type") != "book-chapter":
        container = None
    return {
        "type": kind,
        "title": (_text(m.get("title")) or "")[:500],
        "authors": authors,
        "year": year,
        "container_title": container[:300] if container else None,
        "publisher": (_text(m.get("publisher")) or "")[:300] or None,
        "volume": (_text(m.get("volume")) or "")[:20] or None,
        "issue": (_text(m.get("issue")) or "")[:20] or None,
        "pages": pages,
        "doi": doi,
        "url": None,
        "accessed_on": date.today().isoformat() if kind == "online" else None,
    }


def lookup(settings: Settings, raw_doi: str) -> dict[str, Any]:
    doi = normalize_doi(raw_doi)
    return to_reference(_fetch(settings, doi), doi)
