"""Usulan struktur template dari contoh PDF (daftar isi atau judul halaman)."""

import pytest

from app.modules.templates.pdf_structure import propose
from app.modules.templates.service import structure_errors
from tests.m3 import build_world, login

DOTS = " " + "." * 40 + " "

TOC = "\n".join([
    "Lampiran 13. Format Daftar Isi",          # keterangan template resmi di atas judul
    "DAFTAR ISI",
    "Halaman",
    f"Halaman Judul{DOTS}i",
    f"Halaman Pengesahan{DOTS}ii",
    f"Pernyataan Bebas Plagiasi{DOTS}iii",
    f"Abstrak{DOTS}iv",
    f"Abstract{DOTS}v",
    f"Kata Pengantar{DOTS}vi",
    f"Daftar Isi{DOTS}vii",
    f"Daftar Tabel{DOTS}viii",
    f"BAB I PENDAHULUAN{DOTS}1",
    f"1.1. Latar Belakang{DOTS}1",
    f"1.2. Rumusan Masalah (jika ada){DOTS}2",
    "BAB II TINJAUAN KEPUSTAKAAN (disesuaikan dengan kebutuhan)",
    f"2.1.Teori yang judulnya sangat panjang sehingga{DOTS}",
    f"terpotong ke baris berikut{DOTS}4",
    f"2.1.1. Bagian lebih dalam yang juga panjang{DOTS}",
    f"dan berlanjut{DOTS}5",
    "BAB III",
    f"METODE PENELITIAN{DOTS}7",
    f"Tabel 3.1 Bahan penelitian{DOTS}8",
    f"DAFTAR KEPUSTAKAAN{DOTS}20",
    f"LAMPIRAN{DOTS}25",
    f"Lampiran 1. Data mentah{DOTS}26",
])


def test_toc_proposal_builds_valid_structure():
    p = propose(["SAMPUL", "", TOC, "isi"])
    keys = [i["key"] for i in p.structure]
    assert p.source == "toc" and p.toc_page == 3
    assert keys == ["title_page", "approval_page", "plagiarism_statement", "abstract_id", "abstract_en", "foreword",
                    "toc", "lot", "chapter_1", "chapter_2", "chapter_3", "bibliography", "appendix"]
    ch = {i["key"]: i for i in p.structure}
    assert ch["chapter_1"]["title"] == "PENDAHULUAN"
    assert ch["chapter_1"]["default_headings"] == ["Latar Belakang", "Rumusan Masalah"]
    assert ch["chapter_2"]["title"] == "TINJAUAN KEPUSTAKAAN"
    assert ch["chapter_2"]["default_headings"] == ["Teori yang judulnya sangat panjang sehingga terpotong ke baris berikut"]
    assert ch["chapter_3"]["title"] == "METODE PENELITIAN"   # judul bab di baris sesudah "BAB III"
    assert ch["bibliography"]["toc_title"] == "DAFTAR KEPUSTAKAAN"
    assert not p.notes and structure_errors(p.structure) == []


def test_headings_can_be_left_out():
    p = propose([TOC], include_headings=False)
    assert all("default_headings" not in i or not i["default_headings"]
               for i in p.structure if i["key"].startswith("chapter_"))


def test_fallback_reads_page_titles_without_toc():
    pages = ["101\nLampiran 8. Format Halaman Pengesahan\nPENGESAHAN\nJUDUL",
             "ABSTRAK\nisi abstrak", "KATA PENGANTAR\nSyukur",
             "BAB I\nPENDAHULUAN\n1.1 Latar Belakang\nisi paragraf panjang yang diakhiri titik.",
             "BAB II KESIMPULAN\n2.1 Kesimpulan", "DAFTAR PUSTAKA\nA. 2020."]
    p = propose(pages)
    assert p.source == "headings"
    assert [i["key"] for i in p.structure] == ["title_page", "approval_page", "abstract_id", "foreword",
                                               "chapter_1", "chapter_2", "bibliography"]
    assert p.structure[4]["default_headings"] == ["Latar Belakang"]
    assert structure_errors(p.structure) == []


def test_unreadable_pdf_gives_empty_proposal_with_note():
    p = propose(["", "  ", ""])
    assert p.source == "none" and p.structure == [] and p.notes


def _pdf(lines: list[str]) -> bytes:
    """PDF satu halaman berisi teks (Helvetica) tanpa pustaka tambahan."""
    def esc(t: str) -> str:
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    body = "BT /F1 9 Tf 40 800 Td 11 TL " + " ".join(f"({esc(ln)}) Tj T*" for ln in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> "
            "/Contents 4 0 R >>",
            f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


@pytest.fixture
def world(db):
    w = build_world(db)
    db.commit()
    return w


def test_endpoint_returns_valid_proposal_for_template_admin(client, world):
    login(client, world.admin)
    pdf = _pdf(TOC.splitlines())
    r = client.post("/api/v1/admin/templates/structure-from-pdf", files={"file": ("contoh.pdf", pdf, "application/pdf")},
                    headers={"X-CSRF-Token": client.cookies.get("usk_csrf", "")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["source"] == "toc" and body["errors"] == [] and body["page_count"] == 1
    assert [i["key"] for i in body["structure"]][-2:] == ["bibliography", "appendix"]


def test_endpoint_rejects_students_and_non_pdf(client, world):
    login(client, world.student)
    h = {"X-CSRF-Token": client.cookies.get("usk_csrf", "")}
    url = "/api/v1/admin/templates/structure-from-pdf"
    assert client.post(url, files={"file": ("a.pdf", _pdf(["x"]), "application/pdf")}, headers=h).status_code == 403
    login(client, world.admin)
    h = {"X-CSRF-Token": client.cookies.get("usk_csrf", "")}
    assert client.post(url, files={"file": ("a.txt", b"halo", "text/plain")}, headers=h).status_code == 422
