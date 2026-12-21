# Renderer (`uskrender`)

Mesin render murni: dokumen (`document.schema.json`) + snapshot template beku + referensi + file aset → LaTeX → PDF.
Berevolusi dari `poc/awpoc` (PoC dibekukan dengan salinan layout pack sendiri di `poc/layout_packs/`; perubahan layout pack di sini tidak memengaruhi PoC).

| Bagian | Isi |
|---|---|
| `uskrender/generator.py` | Node → macro `\usk...`; validasi kelengkapan lewat `uskcore.document.validate_complete`; aset dicari di `asset_dir/<id>.<ext>` |
| `uskrender/compiler.py` | lualatex → biber → lualatex ×2 (+ rerun bila diminta), `-no-shell-escape`, `openin_any=r`, `openout_any=p`, batas waktu & halaman, `SOURCE_DATE_EPOCH` tetap |
| `layout_packs/basic/` | Preamble Jinja2 (satu-satunya tempat nilai format diterapkan) |
| `Dockerfile` | Image worker: kode API (modul rendering + Celery) + `uskrender` + TeX Live Debian (trixie) |

Isolasi worker (docker-compose): non-root, root FS read-only, `/tmp` tmpfs, jaringan internal tanpa internet,
`cap_drop: ALL`, `no-new-privileges`, batas CPU/memori/PID. Paket TeX tidak dipasang otomatis saat render.

```bash
pip install -e ../../packages/core -e ".[dev]"
pytest -m "not latex"   # generator
pytest                  # + kompilasi PDF (butuh lualatex & biber)
```
