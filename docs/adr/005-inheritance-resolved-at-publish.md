# ADR-005 — Inheritance diresolusi saat publish dan dibekukan

**Status:** Diterima

**Konteks.** Aturan universitas/fakultas dapat menjadi default prodi (FR-019), tetapi versi published tidak boleh berubah diam-diam (FR-014).

**Keputusan.** Template prodi mendeklarasikan `extends` ke versi base template yang dipin. Override harus eksplisit (alasan + sumber). Saat publish, hasil resolusi disimpan sebagai `resolved_config_json` + `resolution_trace_json`. Renderer hanya membaca hasil resolusi.

**Konsekuensi.** Versi base baru tidak memengaruhi template prodi sampai admin membuat versi baru. Resolusi dites sebagai fungsi murni.
