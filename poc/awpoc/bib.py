"""Konversi metadata referensi (JSON tervalidasi) menjadi file .bib untuk Biber."""

from __future__ import annotations

from .escape import escape_tex

ENTRY_TYPES = {
    "article": "article",
    "book": "book",
    "inproceedings": "inproceedings",
    "thesis": "thesis",
    "online": "online",
    "report": "report",
}

TEXT_FIELDS = ["title", "journal", "booktitle", "publisher", "institution", "volume", "issue"]
FIELD_NAMES = {"journal": "journaltitle", "issue": "number"}


def _name(author: dict) -> str:
    if "organization" in author:
        return "{{" + escape_tex(author["organization"]) + "}}"
    family = "{" + escape_tex(author["family"]) + "}"
    if author.get("given"):
        return family + ", {" + escape_tex(author["given"]) + "}"
    return family


def references_to_bib(references: list[dict]) -> str:
    out: list[str] = []
    for ref in sorted(references, key=lambda r: r["id"]):
        fields: list[tuple[str, str]] = [
            ("author", " and ".join(_name(a) for a in ref["authors"])),
            ("date", str(ref["year"])),
        ]
        for f in TEXT_FIELDS:
            if ref.get(f):
                fields.append((FIELD_NAMES.get(f, f), escape_tex(ref[f])))
        if ref.get("pages"):
            fields.append(("pages", ref["pages"].replace("--", "-").replace("-", "--")))
        # doi/url/urldate sudah dibatasi pola ketat oleh reference.schema.json
        for f in ("doi", "url", "urldate"):
            if ref.get(f):
                fields.append((f, ref[f]))
        body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields)
        out.append(f"@{ENTRY_TYPES[ref['type']]}{{{ref['id']},\n{body}\n}}\n")
    return "\n".join(out)
