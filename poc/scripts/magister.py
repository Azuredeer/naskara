"""Template Tugas Akhir Magister (Tesis) yang diturunkan dari template Tugas Akhir (D3/S1) fakultas yang sama.

Setiap folder fakultas berisi template Diploma/Sarjana dan template Magister. Fakultas yang pedomannya juga mengatur
tesis (mis. FMIPA: Panduan TA-Tesis 2024) memakai aturan yang sama dengan sumber resmi. Fakultas yang pedomannya hanya
untuk D3/S1 mendapat template Magister dari aturan S1 yang sama; isu pedoman mencatat bahwa ketentuan tesis belum
bersumber agar approver memutuskannya sebelum terbit.

Dipanggil di akhir setiap builder fakultas (setelah template S1 dan seed ditulis):
    add_magister(LIB / "tugas-akhir.json", SEED, issue_code="FKG-I7", official=False)
"""

import copy
import json
import re
from pathlib import Path

FILENAME = "tesis.json"

# Teks khusus jenjang sarjana pada sampul, pengesahan, dan pernyataan -> jenjang magister.
REPLACEMENTS = [
    (r"\bSKRIPSI\b", "TESIS"), (r"\bSkripsi\b", "Tesis"), (r"\bskripsi\b", "tesis"),
    (r"\bTUGAS AKHIR\b", "TESIS"), (r"\bTugas Akhir\b", "Tesis"), (r"\btugas akhir\b", "tesis"),
    (r"\bSARJANA\b", "MAGISTER"), (r"\bSarjana\b", "Magister"), (r"\bsarjana\b", "magister"),
]


def to_magister_text(value):
    if isinstance(value, str):
        for pattern, repl in REPLACEMENTS:
            value = re.sub(pattern, repl, value)
        return value
    if isinstance(value, list):
        return [to_magister_text(v) for v in value]
    if isinstance(value, dict):
        # Sumber kutipan (source_ref, source) dikutip apa adanya dari pedoman: tidak diubah.
        return {k: v if k in ("source_ref", "source", "quote") else to_magister_text(v) for k, v in value.items()}
    return value


def magister_snapshot(s1: dict) -> dict:
    snap = copy.deepcopy(s1)
    meta = snap["template"]
    prefix = re.match(r"^(.*?-\d{4})", meta["code"])
    meta["code"] = f"{prefix.group(1) if prefix else meta['code']}-TESIS"
    meta["name"] = meta["name"].replace("Template Tugas Akhir - ", "Template Tugas Akhir Magister - ", 1)
    meta.update(document_type="masters_thesis", version="0.1.0", status="draft", study_program=None)
    snap["structure"] = to_magister_text(snap["structure"])
    if snap.get("options"):
        options = []
        for opt in snap["options"]:
            choices = []
            for c in opt["choices"]:
                if c["value"].startswith("d3"):   # format diploma tidak berlaku untuk tesis
                    continue
                # Aturan tidak diubah (nilainya harus sama dengan aturan pedoman); hanya teks bagian yang disesuaikan.
                choices.append({k: to_magister_text(v) if k in ("structure", "params") else v for k, v in c.items()})
            if len(choices) >= 2:
                options.append({**opt, "choices": choices})
        snap["options"] = options
    return snap


def add_magister(s1_file: Path, seed_file: Path, *, issue_code: str, official: bool,
                 pages: list[int] | None = None, official_note: str = "") -> Path:
    """Tulis `tesis.json` di folder template S1 dan tambahkan ke seed pedoman beserta isunya (idempoten)."""
    s1 = json.loads(s1_file.read_text(encoding="utf-8"))
    snap = magister_snapshot(s1)
    out = s1_file.parent / FILENAME
    out.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    seed = json.loads(seed_file.read_text(encoding="utf-8"))
    rel = f"template-library/{s1_file.parent.name}/{FILENAME}"
    files = seed.pop("template_file", None)
    seed["template_files"] = [f for f in (seed.get("template_files") or ([files] if files else [])) if f != rel] + [rel]
    if official:
        description = ("Pedoman berlaku untuk Tugas Akhir dan Tesis; template Magister memakai aturan yang sama. Teks "
                       "sampul, pengesahan, dan pernyataan disesuaikan dari contoh Tugas Akhir (SKRIPSI/TUGAS AKHIR -> "
                       f"TESIS, Sarjana -> Magister). {official_note}").strip()
        resolution = "Cocokkan teks sampul dan pengesahan dengan contoh tesis yang diterima prodi magister"
    else:
        description = ("Pedoman hanya mengatur Tugas Akhir D3/S1; belum ada panduan tesis program Magister. Template "
                       "Magister memakai aturan S1 yang sama, dengan teks sampul, pengesahan, dan pernyataan disesuaikan "
                       "(SKRIPSI/TUGAS AKHIR -> TESIS, Sarjana -> Magister)")
        resolution = ("Pakai sementara sampai prodi magister memberikan panduan tesis; bila panduan tersedia, buat "
                      "pedoman dan template Magister sendiri")
    issue = {"code": issue_code, "pages": pages or [1], "location": "template Magister (Tesis)",
             "description": description, "proposed_resolution": resolution}
    seed["issues"] = [i for i in seed["issues"] if i["code"] != issue_code] + [issue]
    seed_file.write_text(json.dumps(seed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{out} (Magister, {len(snap['rules'])} aturan, {len(snap['structure'])} bagian)")
    return out
