# uskcore

Logika template yang dipakai bersama oleh API (M3) dan renderer (M5). Fungsi murni, tanpa database.

| Modul | Isi |
|---|---|
| `paths` | Lokasi `packages/schemas` dan layout pack (override: `USK_SCHEMA_DIR`, `USK_LAYOUT_PACK_DIR`) |
| `validate` | `validate_template(snapshot)`: JSON Schema + rule registry + kebutuhan layout pack (syarat **render**) |
| `publish` | `publish_blockers(snapshot, environment)`: syarat **publikasi** (ADR-004) |
| `resolve` | `resolve(child, parents)`: inheritance universitas → fakultas → prodi (ADR-005) |
| `canonical` | JSON kanonik + `content_hash` untuk snapshot yang dibekukan |

Snapshot = objek sesuai `packages/schemas/template.schema.json`.

> Layout pack sementara masih dibaca dari `poc/layout_packs`; dipindah ke `services/renderer` di M5.
> `poc/awpoc` sengaja tidak diubah (artefak PoC); logika di sini adalah turunannya untuk produksi.

```bash
python -m pip install -e ".[dev]" && python -m pytest
```
