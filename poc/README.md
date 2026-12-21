# PoC M1 — JSON → LaTeX → PDF

Proof of concept tanpa database/frontend. Membuktikan bahwa dokumen terstruktur (JSON) dapat diubah secara deterministik menjadi LaTeX dan PDF, dan bahwa aturan format cukup diubah lewat konfigurasi template.

> Semua template di `fixtures/dummy/` adalah **DUMMY**, bukan aturan resmi USK. Sampul PDF yang dihasilkan juga mencetak penanda "TEMPLATE DUMMY".

## Prasyarat
- Python 3.11+
- TeX Live 2023+ dengan `lualatex`, `biber`, paket `fontspec`, `unicode-math`, `biblatex`, `titlesec`, `koma-script`, font `tex-gyre` dan `tex-gyre-math`

## Setup
```bash
cd poc
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows
# .venv/bin/python -m pip install -r requirements.txt     # Linux/macOS
```

## Menjalankan
```bash
# Render dua template DUMMY yang berbeda dari dokumen yang sama
.venv/Scripts/python -m awpoc render --template ../fixtures/dummy/template-a.json --out build/a.pdf
.venv/Scripts/python -m awpoc render --template ../fixtures/dummy/template-b.json --out build/b.pdf

# Simpan direktori build (.tex, .log, .bib) untuk diperiksa
.venv/Scripts/python -m awpoc render --template ../fixtures/dummy/template-a.json --out build/a.pdf --keep-build build/a

# Bandingkan engine
.venv/Scripts/python -m awpoc render --template ../fixtures/dummy/template-a.json --out build/a-xe.pdf --engine xelatex

# Template draft FMIPA USK 2024 (Laporan TA empiris) dengan dokumen contoh DUMMY
.venv/Scripts/python -m awpoc render --template ../template-library/fakultas-matematika-dan-ilmu-pengetahuan-alam/laporan-ta-empiris.json   --document ../fixtures/dummy/document-fmipa.json --references ../fixtures/dummy/references-fmipa.json --out build/fmipa.pdf

# Bangun ulang template FMIPA / fixture-nya
.venv/Scripts/python scripts/build_fmipa_template.py
.venv/Scripts/python scripts/build_fmipa_fixture.py

# Validasi saja
.venv/Scripts/python -m awpoc validate --template ../fixtures/dummy/template-a.json

# Cek apakah template boleh dipublikasikan (template DUMMY selalu ditolak)
.venv/Scripts/python -m awpoc check-publish --template ../fixtures/dummy/template-a.json
```
Render pertama LuaLaTeX bisa memakan ~2 menit karena membangun cache font; render berikutnya ~40 detik.

## Test
```bash
.venv/Scripts/python -m pytest -m "not latex"   # cepat (~20 detik): schema, escaping, generator, publish gating
.venv/Scripts/python -m pytest -m latex         # end-to-end PDF (~3 menit)
.venv/Scripts/python -m pytest                  # semua
UPDATE_SNAPSHOTS=1 .venv/Scripts/python -m pytest -k snapshot   # perbarui golden .tex
```

## Struktur
```
poc/
├── awpoc/
│   ├── validate.py    # JSON Schema + validasi semantik (registry, structure, id, cross-ref, aset)
│   ├── escape.py      # escape_tex: satu-satunya jalur teks pengguna ke LaTeX
│   ├── mathguard.py   # allowlist perintah untuk node equation
│   ├── generator.py   # node -> macro semantik \usk...; TIDAK berisi nilai format
│   ├── bib.py         # referensi JSON -> .bib
│   ├── compiler.py    # lualatex/xelatex + biber, no shell escape, timeout, mapping error
│   ├── publish.py     # gating publikasi (rule wajib approved + provenance)
│   └── __main__.py    # CLI
├── layout_packs/basic/  (salinan beku layout pack per e25655d; renderer produksi memakai ../services/renderer/layout_packs/)
│   ├── pack.json      # daftar rule yang dibutuhkan + support files
│   ├── main.tex.j2    # config -> preamble LaTeX (satu-satunya tempat nilai format diterapkan)
│   ├── indonesian.lbx # string biblatex bahasa Indonesia (DEFAULT PACK)
│   └── indonesian-apa.lbx
├── scripts/           # pembangun template FMIPA & fixture-nya
└── tests/             # 112 test; snapshots/ berisi golden .tex
```
Schema ada di `../packages/schemas/`, fixture di `../fixtures/dummy/`. Hasil dan batasan: `../docs/03-poc-report.md` dan `../docs/05-template-fmipa-draft.md`.
