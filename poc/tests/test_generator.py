"""Generator: determinisme, config-driven, dan snapshot."""

import hashlib
import os
from pathlib import Path

import pytest

from awpoc import POC_DIR
from awpoc.generator import generate
from awpoc.validate import ValidationFailed

SNAPSHOT_DIR = Path(__file__).parent / "snapshots"


def body(tex: str) -> str:
    return tex.split("\\begin{document}", 1)[1]


def preamble(tex: str) -> str:
    return tex.split("\\begin{document}", 1)[0]


def test_deterministic(document, template_a, references, assets):
    a1 = generate(document, template_a, references, assets)
    a2 = generate(document, template_a, references, assets)
    assert a1 == a2


def test_config_change_needs_no_code_change(document, template_a, template_b, references, assets):
    """Bukti utama PoC: dua config berbeda -> body identik, preamble berbeda sesuai config.

    Generator dan layout pack tidak berubah di antara dua pemanggilan ini.
    """
    code_files = sorted((POC_DIR / "awpoc").glob("*.py")) + sorted((POC_DIR / "layout_packs").rglob("*.*"))
    code_hash_before = hashlib.sha256(b"".join(p.read_bytes() for p in code_files)).hexdigest()

    a = generate(document, template_a, references, assets).main_tex
    b = generate(document, template_b, references, assets).main_tex

    code_hash_after = hashlib.sha256(b"".join(p.read_bytes() for p in code_files)).hexdigest()
    assert code_hash_before == code_hash_after
    # Body hanya boleh berbeda pada judul yang berasal dari structure template (juga konfigurasi).
    body_diff = [(x, y) for x, y in zip(body(a).splitlines(), body(b).splitlines()) if x != y]
    assert body_diff == [(r"\uskUnnumberedChapter{ABSTRAK}", r"\uskUnnumberedChapter{ABSTRACT}")]
    pa, pb = preamble(a), preamble(b)
    for expected_a, expected_b in [
        ("paperheight=29.7cm", "paperheight=27.94cm"),
        ("left=4cm", "left=2.5cm"),
        ("\\setmainfont{texgyretermes}", "\\setmainfont{texgyrepagella}"),
        ("\\setstretch{1.5}", "\\setstretch{1}"),
        ("style=authoryear", "style=numeric"),
        ("name={Gambar}", "name={Figure}"),
        ("\\renewcommand{\\thechapter}{\\Roman{chapter}}", "\\counterwithout{figure}{chapter}"),
    ]:
        assert expected_a in pa and expected_a not in pb, expected_a
        assert expected_b in pb and expected_b not in pa, expected_b


def test_changing_single_rule_changes_only_that_setting(document, template_a, references, assets):
    base = generate(document, template_a, references, assets).main_tex
    template_a["rules"]["page.margin_left"]["value"] = {"amount": 35, "unit": "mm"}
    changed = generate(document, template_a, references, assets).main_tex
    diff = [(x, y) for x, y in zip(base.splitlines(), changed.splitlines())
            if x != y and "trailerid" not in x]  # ID PDF = hash konfigurasi, wajar ikut berubah
    assert diff == [("  left=4cm,", "  left=35mm,")]


def test_user_strings_in_config_are_escaped(document, template_a, references, assets):
    template_a["rules"]["lists.toc_title"]["value"] = "ISI } \\input{x} %"
    tex = generate(document, template_a, references, assets).main_tex
    assert "\\input{x}" not in tex
    assert "ISI \\} \\textbackslash{}input\\{x\\} \\%" in tex


def test_metadata_is_escaped(document, template_a, references, assets):
    document["metadata"]["title"] = "Judul \\directlua{os.exit()} 100%"
    tex = generate(document, template_a, references, assets).main_tex
    assert "\\directlua" not in tex


def test_injection_text_is_escaped(document, template_a, references, assets):
    tex = generate(document, template_a, references, assets).main_tex
    assert "\\input{/etc/passwd}" not in tex
    assert "\\textbackslash{}input\\{/etc/passwd\\}" in tex


def test_invalid_document_never_generates(document, template_a, references, assets):
    document["sections"][1]["content"]["content"].append(
        {"type": "raw_latex", "attrs": {"id": "x"}, "content": "\\input{x}"})
    with pytest.raises(ValidationFailed):
        generate(document, template_a, references, assets)


def test_only_cited_references_in_bib(document, template_a, references, assets):
    references.append({"id": "ref-tidak-dikutip", "type": "book", "title": "X",
                       "authors": [{"family": "Y"}], "year": 2000})
    bib = generate(document, template_a, references, assets).bib
    assert "ref-tidak-dikutip" not in bib
    assert "@book{ref-lamport," in bib


def test_node_markers_present(document, template_a, references, assets):
    tex = generate(document, template_a, references, assets).main_tex
    assert "% node:fig-alur" in tex and "% node:eq-model" in tex


@pytest.mark.parametrize("name", ["template-a", "template-b"])
def test_snapshot(name, document, template_a, template_b, references, assets):
    """Golden .tex. Perbarui dengan: UPDATE_SNAPSHOTS=1 pytest"""
    tpl = {"template-a": template_a, "template-b": template_b}[name]
    tex = generate(document, tpl, references, assets).main_tex
    snap = SNAPSHOT_DIR / f"{name}.tex"
    if os.environ.get("UPDATE_SNAPSHOTS") == "1" or not snap.exists():
        snap.parent.mkdir(exist_ok=True)
        snap.write_text(tex, encoding="utf-8", newline="\n")
    assert tex == snap.read_text(encoding="utf-8")
