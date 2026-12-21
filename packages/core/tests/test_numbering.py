import copy
import json
from pathlib import Path

from uskcore.document import validate_complete, validate_draft
from uskcore.numbering import alpha, numbering, roman

REPO = Path(__file__).resolve().parents[3]
DOC = json.loads((REPO / "fixtures/dummy/document-fmipa.json").read_text(encoding="utf-8"))
TPL = json.loads((REPO / "template-library/fakultas-matematika-dan-ilmu-pengetahuan-alam/laporan-ta-empiris.json").read_text(encoding="utf-8"))
REFS = {r["id"] for r in json.loads((REPO / "fixtures/dummy/references-fmipa.json").read_text(encoding="utf-8"))}


def by_kind(nums, kind):
    return [v["label"] for v in nums.values() if v["kind"] == kind]


def test_roman_alpha():
    assert [roman(n) for n in (1, 4, 9, 14, 40)] == ["I", "IV", "IX", "XIV", "XL"]
    assert [alpha(n) for n in (1, 26, 27)] == ["A", "Z", "AA"]


def test_fmipa_numbering():
    nums = numbering(DOC, TPL)
    assert by_kind(nums, "chapter") == ["BAB I", "BAB II", "BAB III", "BAB IV", "BAB V"]
    assert by_kind(nums, "table")[0] == "Tabel 2.1"
    assert by_kind(nums, "figure")[0].startswith("Gambar 2.")
    assert "(2.1)" in by_kind(nums, "equation")
    headings = by_kind(nums, "heading")
    assert headings[0] == "1.1" and all(h.count(".") <= 2 for h in headings)
    assert by_kind(nums, "appendix")[0] == "Lampiran 1"


def test_continuous_float_scope():
    tpl = copy.deepcopy(TPL)
    tpl["rules"]["numbering.float_scope"]["value"] = "continuous"
    tables = by_kind(numbering(DOC, tpl), "table")
    assert tables == [f"Tabel {i}" for i in range(1, len(tables) + 1)]


def test_unnumbered_table():
    d = copy.deepcopy(DOC)
    bio = next(s for s in d["sections"] if s["section_key"] == "chapter_3")
    bio["content"]["content"].insert(0, {"type": "table", "attrs": {"id": "t-bio", "caption": "", "numbered": False},
                                         "content": [{"type": "table_row", "content": [{"type": "table_cell", "content": [
                                             {"type": "paragraph", "attrs": {"id": "pb"}, "content": [{"type": "text", "text": "Nama"}]}]}]}]})
    assert validate_draft(d, TPL, asset_ids={"ASSET-001"}, reference_ids=REFS).ok
    nums = numbering(d, TPL)
    assert "t-bio" not in nums
    # tabel bernomor tanpa judul tetap ditolak schema
    bio["content"]["content"][0]["attrs"]["numbered"] = True
    assert not validate_draft(d, TPL, asset_ids={"ASSET-001"}, reference_ids=REFS).ok


def test_cross_ref_to_unnumbered_table_rejected():
    d = copy.deepcopy(DOC)
    ch = next(s for s in d["sections"] if s["section_key"] == "chapter_3")
    ch["content"]["content"].append({"type": "table", "attrs": {"id": "t-plain", "caption": "", "numbered": False},
                                     "content": [{"type": "table_row", "content": [{"type": "table_cell", "content": [
                                         {"type": "paragraph", "attrs": {"id": "pp"}}]}]}]})
    ch["content"]["content"].append({"type": "paragraph", "attrs": {"id": "pr"}, "content": [
        {"type": "cross_ref", "attrs": {"target_id": "t-plain"}}]})
    r = validate_complete(d, TPL, asset_ids={"ASSET-001"}, reference_ids=REFS)
    assert any("t-plain" in e for e in r.errors)
