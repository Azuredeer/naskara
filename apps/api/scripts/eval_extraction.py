"""Uji akurasi ekstraksi otomatis terhadap kunci jawaban FMIPA USK 2024 (85 aturan yang diekstrak manual).

PERINGATAN BIAYA: memanggil Claude API sungguhan (±US$1–2 untuk panduan 152 halaman). Jalankan hanya dengan izin:

    ANTHROPIC_API_KEY=... python scripts/eval_extraction.py [--out var/eval-fmipa.json]

Tidak menyentuh database. Membandingkan nilai per kunci rule registry:
- benar: nilai sama dengan kunci jawaban (panjang dibandingkan setelah konversi satuan)
- salah: nilai berbeda
- terlewat: kunci jawaban punya nilai, ekstraksi tidak
- tambahan: ekstraksi punya nilai, kunci jawaban tidak (bukan berarti salah — periksa manual)
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from uskcore.validate import to_unit  # noqa: E402

from app.modules.extraction import builder, claude, sources  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
FILES = [("guideline_pdf", REPO / "template" / "_PANDUAN TA-TESIS 2024_Final.pdf"),
         ("template_pdf", REPO / "template" / "template TA 2024.pdf")]
ANSWER = REPO / "template-library" / "fmipa-usk-2024" / "laporan-ta-empiris.json"


def same(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict) and "amount" in a and "amount" in b:
        try:
            return abs(to_unit(a, "pt") - to_unit(b, "pt")) < 0.6
        except KeyError:
            return a == b
    if isinstance(a, int | float) and isinstance(b, int | float) and not isinstance(a, bool):
        return abs(float(a) - float(b)) < 1e-6
    if isinstance(a, str) and isinstance(b, str):
        return a.strip().lower() == b.strip().lower()
    return a == b


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="var/eval-fmipa.json")
    args = ap.parse_args()
    import os

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY belum diisi.", file=sys.stderr)
        return 2
    datas = [p.read_bytes() for _, p in FILES]
    docs = [sources.load(i, p.name, kind, "application/pdf", d)
            for i, ((kind, p), d) in enumerate(zip(FILES, datas, strict=True))]
    prompt = claude.instructions(scope_label="Universitas Syiah Kuala · Fakultas Matematika dan Ilmu Pengetahuan Alam",
                                 document_type=builder.DOC_TYPE_LABEL["undergraduate_thesis"], variant="empiris",
                                 sources=docs)
    t0 = time.time()
    result, usage = claude.call_claude(claude.client_for(os.environ["ANTHROPIC_API_KEY"]), docs, datas, prompt)
    built = builder.build(result, docs)
    answer = {k: v["value"] for k, v in json.loads(ANSWER.read_text(encoding="utf-8"))["rules"].items()}
    got = {r.rule_key: r for r in built.rules}

    rows, counts = [], {"benar": 0, "salah": 0, "terlewat": 0, "tambahan": 0, "sama_sama_kosong": 0}
    for key in sorted(set(answer) | set(got)):
        exp, r = answer.get(key), got.get(key)
        val = r.value if r else None
        if exp is None and val is None:
            verdict = "sama_sama_kosong"
        elif exp is None:
            verdict = "tambahan"
        elif val is None:
            verdict = "terlewat"
        else:
            verdict = "benar" if same(exp, val) else "salah"
        counts[verdict] += 1
        rows.append({"key": key, "verdict": verdict, "expected": exp, "got": val,
                     "page": r.page if r else None, "quote": r.quote if r else None,
                     "quote_check": r.quote_check if r else None})
    graded = counts["benar"] + counts["salah"] + counts["terlewat"]
    report = {"usage": usage, "seconds": round(time.time() - t0, 1), "counts": counts,
              "accuracy_on_answer_key": round(counts["benar"] / graded, 3) if graded else None,
              "precision_of_found": round(counts["benar"] / (counts["benar"] + counts["salah"]), 3)
              if counts["benar"] + counts["salah"] else None,
              "quote_checks": built.summary["quotes"], "sections": [s["key"] for s in built.structure],
              "issues": [i.description for i in built.issues], "rows": rows}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("usage", "seconds", "counts", "accuracy_on_answer_key",
                                             "precision_of_found", "quote_checks")}, ensure_ascii=False, indent=2,
                     default=str))
    print(f"Laporan lengkap: {out}")
    for r in rows:
        if r["verdict"] in ("salah", "terlewat"):
            print(f"  {r['verdict']:9} {r['key']}: harap {r['expected']!r}, dapat {r['got']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
