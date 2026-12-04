import json
import shutil
from pathlib import Path

import pytest
from pypdf import PdfReader

from uskrender.compiler import compile_pdf
from uskrender.generator import ValidationFailed, generate

REPO = Path(__file__).resolve().parents[3]
FIX = REPO / "fixtures" / "dummy"
TPL = json.loads((REPO / "template-library/fmipa-usk-2024/laporan-ta-empiris.json").read_text(encoding="utf-8"))
DOC = json.loads((FIX / "document-fmipa.json").read_text(encoding="utf-8"))
REFS = json.loads((FIX / "references-fmipa.json").read_text(encoding="utf-8"))


def test_generate_fmipa_deterministic():
    a = generate(DOC, TPL, REFS, FIX / "assets")
    b = generate(DOC, TPL, REFS, FIX / "assets")
    assert a.main_tex == b.main_tex and r"\uskChapter{PENDAHULUAN}" in a.main_tex
    assert "assets/ASSET-001.png" in a.assets


def test_incomplete_document_rejected():
    doc = json.loads(json.dumps(DOC))
    doc["metadata"]["dean"] = None
    with pytest.raises(ValidationFailed) as e:
        generate(doc, TPL, REFS, FIX / "assets")
    assert any("dean.name" in x for x in e.value.errors)


def test_logo_used_when_present(tmp_path):
    for f in (FIX / "assets").iterdir():
        shutil.copy(f, tmp_path / f.name)
    shutil.copy(FIX / "assets" / "ASSET-001.png", tmp_path / "usk-logo.png")
    tex = generate(DOC, TPL, REFS, tmp_path).main_tex
    assert r"\includegraphics[width=3.5cm]{assets/usk-logo.png}" in tex and r"\uskLogoPlaceholder" not in tex.split(r"\begin{document}")[1]


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
def test_compile_fmipa(tmp_path):
    src = generate(DOC, TPL, REFS, FIX / "assets")
    result = compile_pdf(src, tmp_path / "out.pdf")
    assert result.page_count == len(PdfReader(str(result.pdf_path)).pages) >= 20
