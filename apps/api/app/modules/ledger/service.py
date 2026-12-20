"""Buku besar berantai hash: tambah blok, periksa rantai, cap waktu ke Bitcoin (OpenTimestamps).

Hash blok = SHA-256 dari JSON kanonik {v, seq, kind, document_id, subject_id, payload_sha256, meta, prev_hash,
created_at}. Berkas JSON kanonik itu dapat diunduh (block_bytes), jadi siapa pun bisa menghitung ulang hash-nya,
memeriksa tanda tangan dengan kunci publik, dan memeriksa bukti .ots di https://opentimestamps.org.
"""

from __future__ import annotations

import hashlib
import logging
import urllib.request
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core import crypto
from app.core.config import Settings
from app.modules.ledger.models import LedgerAnchor, LedgerBlock

log = logging.getLogger("naskara.ledger")

GENESIS_PREV = "0" * 64
_APPEND_LOCK = 0x4E534B52  # "NSKR": kunci advisory agar nomor blok berurutan
_ANCHOR_LOCK = 0x4E534B41
# Format berkas bukti OpenTimestamps (DetachedTimestampFile): magic, versi 1, operasi hash berkas SHA-256 (0x08).
OTS_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"
OTS_VERSION = b"\x01"
OTS_OP_SHA256 = b"\x08"


def block_document(seq: int, kind: str, document_id: uuid.UUID | None, subject_id: uuid.UUID | None,
                   payload_sha256: str, meta: dict[str, Any], prev_hash: str, created_at: datetime) -> dict[str, Any]:
    return {"v": 1, "seq": seq, "kind": kind, "document_id": str(document_id) if document_id else None,
            "subject_id": str(subject_id) if subject_id else None, "payload_sha256": payload_sha256,
            "meta": meta, "prev_hash": prev_hash,
            "created_at": created_at.astimezone(UTC).isoformat(timespec="microseconds")}


def block_bytes(b: LedgerBlock) -> bytes:
    return crypto.canonical_bytes(block_document(b.seq, b.kind, b.document_id, b.subject_id, b.payload_sha256,
                                                 b.meta or {}, b.prev_hash, b.created_at))


def head(db: Session) -> LedgerBlock | None:
    return db.scalar(select(LedgerBlock).order_by(LedgerBlock.seq.desc()).limit(1))


def append(db: Session, kind: str, payload_sha256: str, *, document_id: uuid.UUID | None = None,
           subject_id: uuid.UUID | None = None, meta: dict[str, Any] | None = None) -> LedgerBlock:
    """Tambah satu blok di transaksi yang sama dengan datanya (ikut batal bila transaksi batal)."""
    db.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": _APPEND_LOCK})
    last = head(db)
    if last is None and kind != "genesis":
        last = append(db, "genesis", hashlib.sha256(b"naskara-ledger-genesis").hexdigest(),
                      meta={"note": "Awal buku besar Naskara"})
    seq = (last.seq + 1) if last else 0
    prev = last.block_hash if last else GENESIS_PREV
    now = datetime.now(UTC)
    doc = block_document(seq, kind, document_id, subject_id, payload_sha256, meta or {}, prev, now)
    block_hash = hashlib.sha256(crypto.canonical_bytes(doc)).hexdigest()
    b = LedgerBlock(seq=seq, kind=kind, document_id=document_id, subject_id=subject_id, payload_sha256=payload_sha256,
                    meta=meta or {}, prev_hash=prev, block_hash=block_hash, signature=crypto.sign(block_hash.encode()),
                    signer=crypto.signer_id(), created_at=now)
    db.add(b)
    db.flush()
    return b


@dataclass
class ChainReport:
    ok: bool
    blocks: int
    head_seq: int | None
    head_hash: str | None
    problem: str | None = None
    bad_seq: int | None = None


# Titik terakhir yang sudah terbukti utuh di proses ini: (seq, hash). Pemeriksaan berikutnya cukup mulai dari sini,
# setelah memastikan blok di titik itu masih sama (bila berubah, seluruh rantai diperiksa ulang dari awal).
_verified: tuple[int, str] | None = None


def verify_chain_fast(db: Session) -> ChainReport:
    """Seperti verify_chain, tetapi hanya blok baru sejak pemeriksaan terakhir (untuk tombol Periksa keaslian).

    Pemeriksaan penuh tetap tersedia lewat `ledger-verify` dan /admin/ledger/verify."""
    global _verified
    if _verified is not None:
        seq, h = _verified
        anchor = db.get(LedgerBlock, seq)
        if anchor is not None and anchor.block_hash == h and hashlib.sha256(block_bytes(anchor)).hexdigest() == h:
            r = verify_chain(db, start=anchor)
            if r.ok and r.head_seq is not None:
                _verified = (r.head_seq, r.head_hash or "")
            return r
    r = verify_chain(db)
    _verified = (r.head_seq, r.head_hash or "") if r.ok and r.head_seq is not None else None
    return r


def verify_chain(db: Session, *, start: LedgerBlock | None = None) -> ChainReport:
    """Periksa seluruh rantai: urutan, keterkaitan hash, hash tiap blok, dan tanda tangannya."""
    prev_hash, expected_seq, count, last = GENESIS_PREV, 0, 0, None
    q = select(LedgerBlock).order_by(LedgerBlock.seq)
    if start is not None:
        prev_hash, expected_seq, count, last = start.block_hash, start.seq + 1, start.seq + 1, start
        q = q.where(LedgerBlock.seq > start.seq)
    for b in db.scalars(q.execution_options(yield_per=500)):
        count += 1
        if b.seq != expected_seq:
            return ChainReport(False, count, b.seq, b.block_hash, f"blok #{expected_seq} hilang", b.seq)
        if b.prev_hash != prev_hash:
            return ChainReport(False, count, b.seq, b.block_hash, f"blok #{b.seq} tidak menyambung ke blok sebelumnya",
                               b.seq)
        if hashlib.sha256(block_bytes(b)).hexdigest() != b.block_hash:
            return ChainReport(False, count, b.seq, b.block_hash, f"isi blok #{b.seq} telah diubah", b.seq)
        if not crypto.verify_signature(b.block_hash.encode(), b.signature):
            return ChainReport(False, count, b.seq, b.block_hash, f"tanda tangan blok #{b.seq} tidak sah", b.seq)
        prev_hash, expected_seq, last = b.block_hash, b.seq + 1, b
    return ChainReport(True, count, last.seq if last else None, last.block_hash if last else None)


# --- cap waktu Bitcoin (OpenTimestamps) ----------------------------------------------------------

def latest_anchor(db: Session, *, at_or_after_seq: int | None = None) -> LedgerAnchor | None:
    q = select(LedgerAnchor).where(LedgerAnchor.status == "submitted")
    if at_or_after_seq is not None:
        q = q.where(LedgerAnchor.block_seq >= at_or_after_seq)
        return db.scalar(q.order_by(LedgerAnchor.block_seq).limit(1))
    return db.scalar(q.order_by(LedgerAnchor.block_seq.desc()).limit(1))


def _submit(calendar: str, digest: bytes, timeout: float = 15.0) -> bytes:
    if not calendar.startswith("https://"):
        raise ValueError("kalender OpenTimestamps harus https")
    req = urllib.request.Request(f"{calendar.rstrip('/')}/digest", data=digest, method="POST", headers={  # noqa: S310
        "Accept": "application/vnd.opentimestamps.v1", "User-Agent": "naskara-ledger/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - hanya https (diperiksa di atas)
        body = r.read(10_000)
    if not body:
        raise ValueError("respons kalender kosong")
    return body


def anchor_head(db: Session, settings: Settings, *, force: bool = False) -> LedgerAnchor | None:
    """Kirim hash blok teratas ke kalender OpenTimestamps bila ada blok baru sejak cap terakhir.

    Kalender menggabungkan banyak hash ke satu transaksi Bitcoin (biasanya dalam beberapa jam); bukti lengkap
    dapat dilengkapi kapan saja dengan alat OpenTimestamps standar dari berkas .ots yang kami simpan.
    """
    if not settings.opentimestamps_enabled or not settings.opentimestamps_calendars:
        return None
    if not db.scalar(text("SELECT pg_try_advisory_xact_lock(:k)"), {"k": _ANCHOR_LOCK}):
        return None  # proses lain sedang mencap
    top = head(db)
    if top is None:
        return None
    last = latest_anchor(db)
    if last and last.block_seq >= top.seq:
        return None
    if not force and last and last.created_at > datetime.now(UTC) - timedelta(minutes=settings.anchor_interval_minutes):
        return None
    digest = bytes.fromhex(top.block_hash)
    errors: list[str] = []
    for cal in settings.opentimestamps_calendars:
        try:
            proof = _submit(cal, digest)
        except Exception as e:  # noqa: BLE001 - jaringan/kalender bermasalah: coba kalender lain
            errors.append(f"{cal}: {e}")
            continue
        a = LedgerAnchor(block_seq=top.seq, block_hash=top.block_hash, calendar=cal, status="submitted", proof=proof)
        db.add(a)
        db.flush()
        log.info("buku besar dicap: blok #%s ke %s", top.seq, cal)
        return a
    # Catat kegagalan sekali per blok agar admin melihatnya, tanpa membanjiri tabel.
    if not db.scalar(select(func.count()).select_from(LedgerAnchor)
                     .where(LedgerAnchor.block_seq == top.seq, LedgerAnchor.status == "failed")):
        db.add(LedgerAnchor(block_seq=top.seq, block_hash=top.block_hash, status="failed",
                            error="; ".join(errors)[:2000]))
        db.flush()
    log.warning("gagal mencap buku besar: %s", errors)
    return None


def ots_file(anchor: LedgerAnchor) -> bytes:
    """Berkas .ots standar untuk berkas JSON blok (hash berkas itu = hash blok)."""
    assert anchor.proof is not None
    return OTS_MAGIC + OTS_VERSION + OTS_OP_SHA256 + bytes.fromhex(anchor.block_hash) + anchor.proof


def anchor_info(a: LedgerAnchor | None) -> dict[str, Any] | None:
    if a is None:
        return None
    return {"id": str(a.id), "block_seq": a.block_seq, "calendar": a.calendar, "created_at": a.created_at,
            "ots_url": f"/api/v1/ledger/anchors/{a.id}.ots", "block_url": f"/api/v1/ledger/blocks/{a.block_seq}.json"}


def status(db: Session) -> dict[str, Any]:
    top = head(db)
    failed = db.scalar(select(LedgerAnchor).where(LedgerAnchor.status == "failed")
                       .order_by(LedgerAnchor.created_at.desc()).limit(1))
    last = latest_anchor(db)
    return {
        "blocks": (top.seq + 1) if top else 0,
        "head_seq": top.seq if top else None,
        "head_hash": top.block_hash if top else None,
        "signer": crypto.signer_id(),
        "encryption": {"algorithm": "AES-256-GCM", "development_key": crypto.keyring().development_fallback},
        "last_anchor": anchor_info(last),
        "pending_blocks": (top.seq - last.block_seq) if top and last else ((top.seq + 1) if top else 0),
        "last_anchor_error": ({"at": failed.created_at, "error": failed.error}
                              if failed and (not last or failed.created_at > last.created_at) else None),
    }


# --- pemeriksaan untuk pengguna -----------------------------------------------------------------

def document_integrity(db: Session, doc: Any) -> dict[str, Any]:
    """Untuk pemilik dokumen: setiap revisi dicocokkan tiga arah (isi yang tersimpan ↔ sidik jari revisi ↔ blok
    bertanda tangan), rantai diperiksa utuh, dan dicari cap Bitcoin yang sudah mencakup catatan terakhir."""
    from app.modules.documents.models import DocumentRevision
    from app.modules.documents.service import _sha

    chain = verify_chain_fast(db)
    blocks = {b.subject_id: b for b in db.scalars(select(LedgerBlock).where(LedgerBlock.document_id == doc.id))}
    # Blok milik dokumen ini selalu diperiksa penuh (hash dihitung ulang + tanda tangan), apa pun hasil cache rantai.
    sound = {sid for sid, b in blocks.items()
             if hashlib.sha256(block_bytes(b)).hexdigest() == b.block_hash
             and crypto.verify_signature(b.block_hash.encode(), b.signature)}
    revisions = []
    for rev in db.scalars(select(DocumentRevision).where(DocumentRevision.document_id == doc.id)
                          .order_by(DocumentRevision.revision_no.desc()).limit(20)):
        b = blocks.get(rev.id)
        content_ok = _sha(rev.content_json) == rev.content_sha256
        revisions.append({"revision_no": rev.revision_no, "created_at": rev.created_at, "sha256": rev.content_sha256,
                          "block_seq": b.seq if b else None,
                          "verified": bool(b and rev.id in sound and content_ok
                                           and b.payload_sha256 == rev.content_sha256)})
    renders = [{"kind": b.meta.get("kind"), "created_at": b.created_at, "pdf_sha256": b.payload_sha256,
                "block_seq": b.seq} for b in sorted(blocks.values(), key=lambda x: -x.seq) if b.kind == "render"][:20]
    last_seq = max((b.seq for b in blocks.values()), default=None)
    covering = latest_anchor(db, at_or_after_seq=last_seq) if last_seq is not None else None
    return {
        "encrypted": True,
        "algorithm": "AES-256-GCM",
        "signature": "Ed25519",
        "chain": {"ok": chain.ok, "blocks": chain.blocks, "problem": chain.problem},
        "revisions": revisions,
        "renders": renders,
        "all_verified": chain.ok and all(r["verified"] for r in revisions),
        "anchor": anchor_info(covering),
        "anchor_pending": last_seq is not None and covering is None,
    }


def verify_pdf(db: Session, pdf: bytes) -> dict[str, Any]:
    """Untuk siapa saja (mis. pembimbing): apakah PDF ini persis yang dibuat Naskara, dan kapan."""
    from app.modules.documents.models import Document

    sha = hashlib.sha256(pdf).hexdigest()
    b = db.scalar(select(LedgerBlock).where(LedgerBlock.kind == "render", LedgerBlock.payload_sha256 == sha)
                  .order_by(LedgerBlock.seq).limit(1))
    if b is None:
        return {"found": False, "sha256": sha}
    chain = verify_chain_fast(db)
    doc = db.get(Document, b.document_id) if b.document_id else None
    anchor = latest_anchor(db, at_or_after_seq=b.seq)
    return {
        "found": True, "sha256": sha, "block_seq": b.seq, "created_at": b.created_at,
        "kind": b.meta.get("kind"), "pages": b.meta.get("pages"),
        "document_title": doc.title if doc else None,
        "signature_valid": crypto.verify_signature(b.block_hash.encode(), b.signature),
        "chain_ok": chain.ok,
        "anchor": anchor_info(anchor),
    }
