"""Panggilan Claude API untuk mengekstrak aturan pedoman menjadi data terstruktur.

Satu permintaan per impor: semua berkas (PDF sebagai dokumen; teks & fakta style .docx sebagai teks) + daftar kunci
rule registry → JSON sesuai `ExtractionResult` (structured outputs). Kutipan diverifikasi ulang di server
(verify.py); model tidak pernah menjadi satu-satunya sumber kebenaran.
"""

import base64
import json
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from app.modules.extraction.guide import METADATA_FIELDS, rules_reference
from app.modules.extraction.sources import SourceDoc

MODEL = "claude-opus-5-5"
MAX_TOKENS = 64000
# Harga per 1 juta token (USD) untuk estimasi biaya yang dicatat; tarif resmi dapat berubah.
PRICE_IN, PRICE_OUT, PRICE_CACHE_READ, PRICE_CACHE_WRITE = 4.0, 20.0, 0.20, 5.0


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DocumentInfo(_Strict):
    title: str
    issuer: str | None
    document_number: str | None
    issued_on: str | None            # YYYY-MM-DD bila tertulis
    applies_to: str | None           # mis. "Laporan Tugas Akhir S1" sesuai dokumen


class ExtractedRule(_Strict):
    key: str
    value_json: str                  # nilai JSON sesuai bentuk di daftar kunci, mis. {"amount": 3.5, "unit": "cm"}
    source_file_index: int
    page: int | None                 # nomor halaman FISIK berkas PDF (1 = halaman pertama berkas)
    quote: str                       # kalimat persis dari dokumen
    confidence: Literal["high", "medium", "low"]
    note: str | None


class Param(_Strict):
    name: str
    text: str | None
    lines: list[str]


class ExtractedSection(_Strict):
    key: str
    kind: Literal["generated", "editable"]
    source: Literal["cover", "title_page", "approval_page", "statement", "toc", "list_of_figures",
                    "list_of_tables", "list_of_appendices", "bibliography"] | None
    render_as: Literal["unnumbered_chapter", "chapter", "appendix", "abstract"] | None
    title: str | None
    toc_title: str | None
    title_locked: bool
    hide_page_number: bool
    required: bool
    repeatable: bool
    min: int | None
    max: int | None
    min_items: int | None
    default_headings: list[str]
    requires_metadata: list[str]
    params: list[Param]
    source_file_index: int | None
    page: int | None
    quote: str | None


class ExtractedIssue(_Strict):
    title: str
    description: str
    proposed_resolution: str | None
    source_file_index: int | None
    page: int | None
    quote: str | None


class UnsupportedItem(_Strict):
    description: str
    source_file_index: int | None
    page: int | None
    quote: str | None


class ExtractionResult(_Strict):
    document: DocumentInfo
    rules: list[ExtractedRule]
    structure: list[ExtractedSection]
    issues: list[ExtractedIssue]
    unsupported: list[UnsupportedItem]


SYSTEM = """Anda mengekstrak aturan format penulisan karya ilmiah dari dokumen resmi kampus (panduan penulisan, \
contoh/template halaman, dokumen Word template). Hasil Anda menjadi DRAF template yang diperiksa manusia sebelum \
dipakai mahasiswa, jadi ketepatan dan jejak sumber lebih penting daripada kelengkapan.

Prinsip:
1. Hanya gunakan isi dokumen. Jangan mengisi dari kebiasaan umum atau pengetahuan Anda. Aturan yang tidak tertulis \
   atau tidak terlihat di dokumen: JANGAN dicantumkan.
2. Setiap aturan, bagian struktur, dan isu wajib punya kutipan PERSIS dari dokumen (salin kata per kata, maksimal \
   sekitar 300 karakter) dan nomor halaman FISIK berkas PDF (halaman pertama berkas = 1, bukan nomor yang tercetak).
3. Bila dokumen memberi rentang atau kata "diupayakan"/"sebaiknya", pilih nilai yang paling sesuai, jelaskan di note, \
   dan buat isu agar peninjau memutuskan.
4. Bila dua berkas atau dua bagian saling bertentangan, buat isu dan pakai nilai dari teks panduan resmi.
5. Fakta style Word yang sudah disertakan tidak perlu diulang, kecuali panduan tertulis menyatakan nilai berbeda \
   (buat isu).
6. Aturan yang tidak cocok dengan kunci mana pun di daftar: masukkan ke `unsupported` (jangan dipaksakan).
7. Tulis note, judul isu, dan deskripsi dalam bahasa Indonesia yang ringkas.

Struktur dokumen (`structure`): urutan halaman/bagian untuk jenis dokumen yang diminta, dari halaman judul sampai \
lampiran. Gunakan kunci baku bila sesuai: cover, title_page, approval_page, plagiarism_statement, declaration, \
abstract_id, abstract_en, foreword, toc, lot, lof, loa, chapter_1 … chapter_N, bibliography, glossary, appendix, \
biodata; kunci lain: huruf kecil dan garis bawah.
- kind=generated untuk halaman yang dibuat otomatis dari data (source: cover/title_page/approval_page/statement/toc/\
list_of_tables/list_of_figures/list_of_appendices/bibliography). kind=editable untuk bagian yang ditulis mahasiswa \
(render_as: chapter untuk bab bernomor, unnumbered_chapter untuk kata pengantar/deklarasi/dll., abstract, appendix).
- Bab: title = judul bab persis (mis. "PENDAHULUAN"), title_locked=true bila judulnya ditetapkan; default_headings = \
subjudul yang diwajibkan/dicontohkan panduan.
- params halaman generated: teks baku halaman tersebut, dengan placeholder {field} untuk data mahasiswa. Field yang \
tersedia: """ + ", ".join(METADATA_FIELDS) + """. Contoh param title_page: doc_type ("SKRIPSI"), purpose (kalimat \
"Diajukan untuk ..."), by_label ("Oleh:"), institution_lines (baris-baris blok institusi). approval_page: heading, \
identity (baris "Label|{field}"), signatures_1/signatures_2 (baris "Jabatan|{nama}|NIP. {nip}"), footer. statement: \
title, intro, identity, paragraphs, place_date, closing_label, signer_name, signer_id. Nama fakultas/universitas \
yang tertulis tetap boleh ditulis langsung.
- requires_metadata: field yang dipakai halaman itu (dari daftar field di atas).
"""


def _content(sources: list[SourceDoc], files: list[bytes], instructions: str) -> list[dict[str, Any]]:
    content: list[dict[str, Any]] = []
    for doc, data in zip(sources, files, strict=True):
        label = f"Berkas {doc.index}: {doc.filename} ({doc.kind})"
        if doc.mime_type == "application/pdf":
            content.append({"type": "document", "title": label[:500],
                            "source": {"type": "base64", "media_type": "application/pdf",
                                       "data": base64.b64encode(data).decode()}})
        else:
            facts = "\n".join(f"- {f.rule_key} = {json.dumps(f.value, ensure_ascii=False)} ({f.evidence})"
                              for f in doc.style_facts) or "- (tidak ada)"
            text = (f"{label}\nFakta style Word (sudah dibaca otomatis):\n{facts}\n\n"
                    f"Teks dokumen Word (nama style dalam kurung siku):\n{doc.docx_text}")
            content.append({"type": "text", "text": text})
    content.append({"type": "text", "text": instructions})
    return content


def instructions(*, scope_label: str, document_type: str, variant: str | None, sources: list[SourceDoc]) -> str:
    files = "\n".join(f"- Berkas {d.index}: {d.filename} — {d.kind}, {d.page_count} halaman"
                      + (f", {len(d.scanned_pages)} halaman hasil scan" if d.scanned_pages else "") for d in sources)
    return (f"Cakupan pedoman: {scope_label}\nJenis dokumen yang dibuatkan template: {document_type}"
            + (f" (varian: {variant})" if variant else "") + f"\n\nBerkas:\n{files}\n\n"
            "Daftar kunci aturan yang didukung aplikasi (kunci: arti. bentuk nilai). Tulis value_json sebagai JSON "
            "valid dengan bentuk persis itu:\n" + rules_reference() + "\n\nEkstrak sekarang sesuai prinsip di atas.")


def estimate_cost(usage: Any) -> float:
    def g(name: str) -> int:
        return int(getattr(usage, name, 0) or 0)
    return round((g("input_tokens") * PRICE_IN + g("output_tokens") * PRICE_OUT
                  + g("cache_read_input_tokens") * PRICE_CACHE_READ
                  + g("cache_creation_input_tokens") * PRICE_CACHE_WRITE) / 1_000_000, 4)


class ExtractionFailed(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def call_claude(client: Any, sources: list[SourceDoc], files: list[bytes], prompt: str
                ) -> tuple[ExtractionResult, dict[str, Any]]:
    """Kembalikan (hasil, info pemakaian). `client` = anthropic.Anthropic() (di-inject agar dapat diuji)."""
    import anthropic

    schema = ExtractionResult.model_json_schema()
    try:
        # Streaming: masukan & keluaran panjang (dokumen ratusan halaman) aman dari timeout HTTP.
        # Fallback sisi server: bila model utama menolak (refusal), permintaan dijalankan ulang di model lain.
        with client.beta.messages.stream(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM,
            messages=[{"role": "user", "content": _content(sources, files, prompt)}],
            output_config={"effort": "high", "format": {"type": "json_schema", "schema": schema}},
            cache_control={"type": "ephemeral"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        ) as stream:
            message = stream.get_final_message()
    except anthropic.AuthenticationError as e:
        raise ExtractionFailed("AI_AUTH", "API key Anthropic tidak valid. Periksa ANTHROPIC_API_KEY.") from e
    except anthropic.RateLimitError as e:
        raise ExtractionFailed("AI_RATE_LIMIT", "Batas pemakaian Claude API tercapai. Coba lagi beberapa saat.") from e
    except anthropic.BadRequestError as e:
        raise ExtractionFailed("AI_BAD_REQUEST", f"Permintaan ditolak Claude API: {e.message}"[:500]) from e
    except anthropic.APIStatusError as e:
        raise ExtractionFailed("AI_UNAVAILABLE", f"Claude API sedang bermasalah ({e.status_code}). Coba lagi.") from e
    except anthropic.APIConnectionError as e:
        raise ExtractionFailed("AI_UNAVAILABLE", "Server tidak dapat terhubung ke Claude API.") from e

    usage = {"model": getattr(message, "model", MODEL), "request_id": getattr(message, "_request_id", None),
             "input_tokens": getattr(message.usage, "input_tokens", 0),
             "output_tokens": getattr(message.usage, "output_tokens", 0),
             "cache_read_input_tokens": getattr(message.usage, "cache_read_input_tokens", 0) or 0,
             "cost_usd": estimate_cost(message.usage), "stop_reason": message.stop_reason}
    if message.stop_reason == "refusal":
        raise ExtractionFailed("AI_REFUSED", "Claude menolak memproses dokumen ini.")
    if message.stop_reason == "max_tokens":
        raise ExtractionFailed("AI_TRUNCATED", "Hasil ekstraksi terpotong (dokumen terlalu panjang). Pecah berkasnya.")
    text = next((b.text for b in message.content if getattr(b, "type", None) == "text"), None)
    if not text:
        raise ExtractionFailed("AI_EMPTY", "Claude tidak mengembalikan hasil.")
    try:
        return ExtractionResult.model_validate_json(text), usage
    except ValueError as e:
        raise ExtractionFailed("AI_INVALID_OUTPUT", "Hasil Claude tidak sesuai format yang diharapkan.") from e


ClientFactory = Callable[[], Any]


def client_for(api_key: str | None) -> Any:
    import anthropic

    # Satu permintaan bisa berjalan beberapa menit (dokumen panjang).
    return anthropic.Anthropic(api_key=api_key, timeout=900.0, max_retries=2)
