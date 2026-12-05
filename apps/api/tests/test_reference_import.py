"""Impor referensi dari BibTeX dan pencarian DOI (Crossref, di-mock)."""

import urllib.error

import pytest

from app.modules.audit.models import AuditLog
from app.modules.references import bibtex, crossref
from tests.conftest import csrf_headers, register

R = "/api/v1/references"

SAMPLE = r"""
% ekspor Zotero, dengan komentar dan email@contoh.id di teks bebas
@string{jfis = "Jurnal Fisika"}
@comment{abaikan ini}

@article{kim2002,
  author  = {Kim, Jae and Lee, S. and others},
  title   = {Analisis {DNA} pada Tanaman {\"O}ksidatif},
  journal = jfis # " Indonesia",
  year    = 2002,
  volume  = {12}, number = "3",
  pages   = {10--20},
  doi     = {https://doi.org/10.1234/ABC.2002.01},
}

@phdthesis{nur2019,
  author = {Nur Aisyah and Ludwig van der Berg},
  title  = "Model Numerik Gelombang",
  school = {Universitas Syiah Kuala},
  year   = {2019}
}

@misc{bps,
  author = {{Badan Pusat Statistik}},
  title  = {Statistik Aceh 2023},
  howpublished = {\url{https://aceh.bps.go.id/statistik}},
  urldate = {2024-01-15},
  year = {2023},
}

@article{elocator, author={Doe, J.}, title={Artikel E-locator}, journal={PLOS}, year={2021}, pages={e1234}}
@patent{p1, author={X, Y}, title={Paten}, year={2020}}
@book{noyear, author={Doe, J.}, title={Tanpa Tahun}}
@inproceedings{dup, author={Kim, J.}, title={Analisis DNA pada Tanaman Öksidatif}, booktitle={Prosiding}, year={2002}}
"""


# --- parser -----------------------------------------------------------------------------------

def test_parser_handles_common_bibtex():
    entries = {e.key: e for e in bibtex.parse(SAMPLE)}
    assert list(entries) == ["kim2002", "nur2019", "bps", "elocator", "p1", "noyear", "dup"]

    kim = entries["kim2002"].reference
    assert kim["title"] == "Analisis DNA pada Tanaman Öksidatif"
    assert kim["authors"] == [{"family": "Kim", "given": "Jae"}, {"family": "Lee", "given": "S."}]  # "others" dibuang
    assert kim["container_title"] == "Jurnal Fisika Indonesia"     # @string + gabungan '#'
    assert (kim["year"], kim["volume"], kim["issue"], kim["pages"]) == (2002, "12", "3", "10-20")
    assert kim["doi"] == "10.1234/ABC.2002.01"

    nur = entries["nur2019"].reference
    assert nur["type"] == "thesis" and nur["publisher"] == "Universitas Syiah Kuala"
    assert nur["authors"] == [{"family": "Aisyah", "given": "Nur"}, {"family": "van der Berg", "given": "Ludwig"}]

    bps = entries["bps"].reference
    assert bps["type"] == "online" and bps["authors"] == [{"organization": "Badan Pusat Statistik"}]
    assert bps["url"] == "https://aceh.bps.go.id/statistik" and bps["accessed_on"] == "2024-01-15"

    assert entries["elocator"].reference["pages"] is None and entries["elocator"].warnings
    assert "belum didukung" in entries["p1"].errors[0]
    assert entries["noyear"].errors == ["tahun tidak ditemukan"]


@pytest.mark.parametrize("src,expected", [
    (r"Caf\'e", "Café"), (r"{\c{c}}a", "ça"), (r"Stra{\ss}e", "Straße"), (r"\emph{Penting}", "Penting"),
    (r"A~B", "A B"), (r"1990--2000", "1990–2000"), (r"\&\%", "&%"),
])
def test_latex_to_text(src, expected):
    assert bibtex.latex_to_text(src) == expected


@pytest.mark.parametrize("bad", ["@article{x, title = {tidak ditutup", '@book{y, title = "kutip}'])
def test_parser_reports_broken_input(bad):
    with pytest.raises(bibtex.BibtexError):
        bibtex.parse(bad)


# --- API impor --------------------------------------------------------------------------------

def test_preview_and_import(client, db):
    register(client)
    h = csrf_headers(client)
    existing = client.post(R, headers=h, json={"type": "book", "title": "Statistik Aceh 2023", "authors": [{"organization": "BPS"}],
                                               "year": 2023}).json()

    p = client.post(f"{R}/import/preview", headers=h, json={"bibtex": SAMPLE})
    assert p.status_code == 200, p.text
    status = {i["key"]: i["status"] for i in p.json()["items"]}
    assert status == {"kim2002": "ok", "nur2019": "ok", "bps": "duplicate", "elocator": "ok", "p1": "invalid",
                      "noyear": "invalid", "dup": "duplicate"}
    items = {i["key"]: i for i in p.json()["items"]}
    assert items["bps"]["duplicate_of"] == existing["id"]          # sudah ada di pustaka (judul + tahun)
    assert items["dup"]["duplicate_of"] is None                    # duplikat di dalam berkas yang sama
    assert (p.json()["ok"], p.json()["duplicates"], p.json()["invalid"]) == (3, 2, 2)
    assert client.get(R).json() and len(client.get(R).json()) == 1  # pratinjau tidak menyimpan apa pun

    ok = [i["reference"] for i in p.json()["items"] if i["status"] == "ok"]
    r = client.post(f"{R}/import", headers=h, json={"references": ok + [ok[0]]})
    assert r.status_code == 201, r.text
    assert len(r.json()["created"]) == 3 and len(r.json()["skipped"]) == 1
    assert len(client.get(R).json()) == 4

    # impor ulang: semuanya dilewati
    again = client.post(f"{R}/import", headers=h, json={"references": ok}).json()
    assert again["created"] == [] and len(again["skipped"]) == 3


def test_import_validates_like_manual_entry(client):
    register(client)
    h = csrf_headers(client)
    r = client.post(f"{R}/import", headers=h, json={"references": [{"type": "article", "title": "X", "authors": [], "year": 2020}]})
    assert r.status_code == 422
    r = client.post(f"{R}/import/preview", headers=h, json={"bibtex": "@article{x, title = {tidak ditutup"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_bibtex"


def test_import_routes_do_not_shadow_reference_ids(client):
    register(client)
    assert client.get(f"{R}/lookup").status_code == 422          # parameter doi wajib, bukan "id tidak valid"


# --- pencarian DOI ----------------------------------------------------------------------------

CROSSREF = {
    "type": "journal-article",
    "title": ["Pemodelan <i>in silico</i> Protein"],
    "author": [{"given": "Siti", "family": "Rahma"}, {"name": "Tim Riset Aceh"}],
    "container-title": ["Jurnal Biologi"],
    "publisher": "Penerbit USK",
    "volume": "7", "issue": "2", "page": "101-115",
    "published-print": {"date-parts": [[2020, 5]]},
}


def test_doi_lookup_maps_crossref(client, monkeypatch):
    calls = []
    monkeypatch.setattr(crossref, "_fetch", lambda s, doi: calls.append(doi) or CROSSREF)
    register(client)
    r = client.get(f"{R}/lookup", params={"doi": "https://doi.org/10.5555/ABC-1"})
    assert r.status_code == 200, r.text
    ref = r.json()["reference"]
    assert calls == ["10.5555/ABC-1"]
    assert ref["title"] == "Pemodelan in silico Protein"          # markup JATS dibuang
    assert ref["authors"] == [{"family": "Rahma", "given": "Siti"}, {"organization": "Tim Riset Aceh"}]
    assert (ref["type"], ref["year"], ref["pages"], ref["container_title"]) == ("article", 2020, "101-115", "Jurnal Biologi")
    assert r.json()["errors"] == [] and r.json()["duplicate_of"] is None


def test_doi_lookup_errors(client, monkeypatch):
    register(client)
    assert client.get(f"{R}/lookup", params={"doi": "bukan-doi-sama-sekali"}).json()["error"]["code"] == "invalid_doi"

    def not_found(s, doi):
        raise urllib.error.HTTPError("u", 404, "nf", None, None)  # type: ignore[arg-type]
    monkeypatch.setattr(crossref.urllib.request, "urlopen", lambda *a, **k: not_found(None, None))
    r = client.get(f"{R}/lookup", params={"doi": "10.5555/hilang"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "doi_not_found"

    def down(*a, **k):
        raise urllib.error.URLError("tidak ada jaringan")
    monkeypatch.setattr(crossref.urllib.request, "urlopen", down)
    r = client.get(f"{R}/lookup", params={"doi": "10.5555/apa"})
    assert r.status_code == 502 and r.json()["error"]["code"] == "doi_lookup_unavailable"


def test_doi_lookup_rate_limited_and_disabled(client, db, monkeypatch):
    monkeypatch.setattr(crossref, "_fetch", lambda s, doi: CROSSREF)
    me = register(client)
    for _ in range(60):
        db.add(AuditLog(action="references.doi_lookup", entity_type="user", actor_id=me["user"]["id"]))
    db.flush()
    assert client.get(f"{R}/lookup", params={"doi": "10.5555/x"}).status_code == 429

    from app.core.config import get_settings
    from tests.conftest import settings_for_test

    s = settings_for_test()
    s.crossref_enabled = False
    client.app.dependency_overrides[get_settings] = lambda: s
    r = client.get(f"{R}/lookup", params={"doi": "10.5555/x"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "doi_lookup_disabled"
