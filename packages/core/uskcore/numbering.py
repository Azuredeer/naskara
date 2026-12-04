"""Penomoran yang akan dicetak renderer, untuk ditampilkan di editor (bab, subjudul, tabel, gambar, persamaan,
lampiran). Aturannya meniru layout pack `basic` (\thechapter, \thesection, float per bab/berurutan) dan
diuji terhadap PDF; LaTeX tetap sumber kebenaran saat render."""

from typing import Any

from uskcore.document import iter_nodes

_ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
          (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def roman(n: int) -> str:
    out = ""
    for value, sym in _ROMAN:
        while n >= value:
            out += sym
            n -= value
    return out


def alpha(n: int) -> str:
    out = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def numbering(document: dict, template: dict) -> dict[str, dict[str, Any]]:
    """{id: {kind, number, label}} untuk section bab/lampiran dan node bernomor."""
    rules = {k: r["value"] for k, r in template["rules"].items()}
    structure = {s["key"]: s for s in template["structure"]}
    depth = rules.get("heading.numbering_depth") or 0
    per_chapter = rules.get("numbering.float_scope") == "per_chapter"
    chap_prefix = rules.get("heading.chapter.label_prefix") or ""
    app_prefix = rules.get("heading.appendix.label_prefix") or ""
    labels = {"table": rules.get("caption.table.label") or "", "figure": rules.get("caption.figure.label") or ""}

    out: dict[str, dict[str, Any]] = {}
    chapter = appendix = 0
    floats = {"table": 0, "figure": 0, "equation": 0}

    def float_number(kind: str) -> str:
        floats[kind] += 1
        return f"{chapter}.{floats[kind]}" if per_chapter and chapter else str(floats[kind])

    for sec in document["sections"]:
        item = structure.get(sec["section_key"]) or {}
        render_as = item.get("render_as")
        in_chapter = render_as == "chapter"
        if in_chapter:
            chapter += 1
            if per_chapter:
                floats = dict.fromkeys(floats, 0)
            num = roman(chapter) if rules.get("heading.chapter.number_style") == "roman_upper" else str(chapter)
            out[sec["id"]] = {"kind": "chapter", "number": num, "label": f"{chap_prefix} {num}".strip()}
        elif render_as == "appendix":
            appendix += 1
            num = alpha(appendix) if rules.get("heading.appendix.number_style") == "alpha_upper" else str(appendix)
            out[sec["id"]] = {"kind": "appendix", "number": num, "label": f"{app_prefix} {num}".strip()}

        counters = [0, 0, 0]
        for node in iter_nodes(sec["content"]["content"]):
            t, a = node.get("type"), node.get("attrs") or {}
            if t == "heading" and in_chapter and a["level"] <= depth:
                lvl = a["level"]
                counters[lvl - 1] += 1
                for i in range(lvl, 3):
                    counters[i] = 0
                num = ".".join([str(chapter), *map(str, counters[:lvl])])
                out[a["id"]] = {"kind": "heading", "number": num, "label": num}
            elif t in ("table", "figure") and (t != "table" or a.get("numbered", True)):
                num = float_number(t)
                out[a["id"]] = {"kind": t, "number": num, "label": f"{labels[t]} {num}".strip()}
            elif t == "equation" and a.get("numbered", True):
                num = float_number("equation")
                out[a["id"]] = {"kind": "equation", "number": num, "label": f"({num})"}
    return out
