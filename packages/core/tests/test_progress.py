from uskcore.document import document_progress

TPL = {"structure": [
    {"key": "title_page", "kind": "generated", "requires_metadata": ["title", "author", "supervisors.0.name"]},
    {"key": "abstract", "kind": "editable", "required": True, "requires_metadata": ["keywords_id"]},
    {"key": "chapter_1", "kind": "editable", "required": True},
    {"key": "chapter_2", "kind": "editable", "required": True},
    {"key": "appendix", "kind": "editable", "repeatable": True},
]}


def _sec(key, *blocks):
    return {"id": f"s-{key}", "section_key": key, "content": {"type": "doc", "content": list(blocks)}}


H = {"type": "heading", "attrs": {"id": "h1", "level": 1}, "content": [{"type": "text", "text": "Latar Belakang"}]}
P = {"type": "paragraph", "attrs": {"id": "p1"}, "content": [{"type": "text", "text": "Isi."}]}
EMPTY = {"type": "paragraph", "attrs": {"id": "p2"}}


def test_progress_counts_writing_not_template_headings_and_metadata():
    doc = {"metadata": {"title": "X", "author": "Y", "supervisors": [], "keywords_id": []},
           "sections": [_sec("abstract", P), _sec("chapter_1", H, EMPTY)]}       # chapter_2 wajib belum ada
    p = document_progress(doc, TPL)
    assert (p["sections_written"], p["sections_total"]) == (1, 3)
    assert (p["data_filled"], p["data_total"]) == (2, 4)
    assert p["percent"] == round(100 * 3 / 7)


def test_progress_complete_document_is_100():
    doc = {"metadata": {"title": "X", "author": "Y", "supervisors": [{"name": "Z"}], "keywords_id": ["a"]},
           "sections": [_sec("abstract", P), _sec("chapter_1", H, P), _sec("chapter_2", P)]}
    assert document_progress(doc, TPL)["percent"] == 100
