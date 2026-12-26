"""CLI operasional.

  python -m app.cli create-superadmin --email admin@example.com --name "Admin"   (password diminta interaktif
                                                                                 atau dari env USK_ADMIN_PASSWORD)
  python -m app.cli seed-org [--file seed/org.json]
  python -m app.cli seed-fmipa     (pedoman FMIPA USK 2024 + template draft; butuh seed-org)
  python -m app.cli seed-fkp       (pedoman FKP USK 2024 + template draf Skripsi & Proposal; butuh seed-org)
  python -m app.cli seed-fh        (pedoman FH USK 2018-2023 + template draf Ilmu Hukum (Skripsi, Memorandum Hukum,
                                   Studi Kasus, Usulan Penelitian) dan template umum FH; butuh seed-org)
  python -m app.cli seed-ft        (pedoman FT USK: template umum D3/S1 dengan pilihan format prodi Teknik Industri,
                                   Teknik Komputer, Teknik Mesin, D3 Teknik Listrik + Magister; butuh seed-org)
  python -m app.cli seed-fkg       (pedoman FKG USK 2026 + template draf Tugas Akhir & Proposal; butuh seed-org)
  python -m app.cli seed-fp        (pedoman FP USK 2021 + template draf Tugas Akhir Diploma/Sarjana & Magister;
                                   butuh seed-org)
  python -m app.cli seed-assets    (logo USK; butuh seed-org)
  python -m app.cli generate-keys  (kunci enkripsi dokumen & kunci tanda tangan buku besar untuk .env produksi)
  python -m app.cli security-migrate  (enkripsi data lama + catat riwayat lama ke buku besar; aman diulang)
  python -m app.cli ledger-verify  (periksa seluruh rantai buku besar)
  python -m app.cli ledger-anchor  (cap waktu blok teratas ke Bitcoin lewat OpenTimestamps sekarang)
"""

import argparse
import getpass
import json
import os
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registrasi semua model untuk relasi FK)
from app.core import security
from app.core.config import get_settings
from app.core.db import get_engine
from app.core.enums import AppRole, DegreeLevel, UserStatus
from app.core.errors import AppError
from app.modules.access import service as access
from app.modules.audit.service import record
from app.modules.auth.models import User
from app.modules.auth.service import check_password_policy, find_user_by_email, normalize_email
from app.modules.org.models import Department, Faculty, StudyProgram, University

SEED_FILE = Path(__file__).resolve().parent.parent / "seed" / "org.json"


def create_superadmin(db: Session, email: str, name: str, password: str) -> User:
    settings = get_settings()
    check_password_policy(password, settings, email=email)
    user = find_user_by_email(db, email)
    if user is None:
        user = User(email=normalize_email(email), display_name=name, status=UserStatus.active,
                    password_hash=security.hash_password(password))
        db.add(user)
        db.flush()
    if not access.has_role(db, user.id, {AppRole.super_admin}):
        access.grant(db, user_id=user.id, role=AppRole.super_admin, scope=access.GLOBAL, granted_by=None)
    record(db, action="role.granted", entity_type="user", entity_id=user.id, via="cli", role="super_admin")
    return user


def _get_or_create(db: Session, model: type, lookup: dict, values: dict) -> tuple[object, bool]:
    obj = db.scalar(select(model).filter_by(**lookup))
    if obj:
        return obj, False
    obj = model(**lookup, **values)
    db.add(obj)
    db.flush()
    return obj, True


def seed_org(db: Session, data: dict) -> list[str]:
    created = []
    for u in data["universities"]:
        uni, new = _get_or_create(db, University, {"code": u["code"]}, {"name": u["name"]})
        created += [f"university {u['code']}"] if new else []
        for f in u.get("faculties", []):
            fac, new = _get_or_create(db, Faculty, {"university_id": uni.id, "code": f["code"]}, {"name": f["name"]})
            created += [f"faculty {f['code']}"] if new else []
            deps = {}
            for d in f.get("departments", []):
                dep, new = _get_or_create(db, Department, {"faculty_id": fac.id, "code": d["code"]},
                                          {"name": d["name"]})
                deps[d["code"]] = dep
                created += [f"department {d['code']}"] if new else []
            for sp in f.get("study_programs", []):
                dep = deps.get(sp.get("department_code"))
                _, new = _get_or_create(db, StudyProgram, {"faculty_id": fac.id, "code": sp["code"]}, {
                    "name": sp["name"], "department_id": dep.id if dep else None,
                    "degree_level": DegreeLevel(sp["degree_level"]), "degree_title": sp.get("degree_title")})
                created += [f"study_program {sp['code']}"] if new else []
    return created


def seed_assets(db: Session) -> list[str]:
    """Logo USK (diekstrak dari template resmi) di scope universitas USK, dengan dua kunci: `usk-logo` (template
    FMIPA lama) dan `logo` (kunci generik yang dipakai katalog bagian template untuk kampus mana pun)."""
    from app.core.enums import ScopeType
    from app.core.storage import get_storage
    from app.modules.guidelines.files import put_institution_asset
    from app.modules.guidelines.models import InstitutionAsset

    uni = db.scalar(select(University).where(University.code == "USK"))
    if uni is None:
        raise AppError("Universitas USK belum ada. Jalankan seed-org dulu.")
    data = (SEED_FILE.parent / "assets" / "usk-logo.jpg").read_bytes()
    created = []
    for key in ("usk-logo", "logo"):
        if db.scalar(select(InstitutionAsset).where(InstitutionAsset.asset_key == key,
                                                    InstitutionAsset.scope_id == uni.id)):
            continue
        put_institution_asset(db, get_storage(), get_settings(), scope=access.Scope(ScopeType.university, uni.id),
                              asset_key=key, data=data, filename="usk-logo.jpg", actor_id=None)
        created.append(f"aset {key} (universitas USK)")
    return created


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create-superadmin")
    p.add_argument("--email", required=True)
    p.add_argument("--name", required=True)
    s = sub.add_parser("seed-org")
    s.add_argument("--file", type=Path, default=SEED_FILE)
    sub.add_parser("seed-fmipa")
    sub.add_parser("seed-fkp")
    sub.add_parser("seed-fh")
    sub.add_parser("seed-ft")
    sub.add_parser("seed-fkg")
    sub.add_parser("seed-fp")
    sub.add_parser("seed-assets")
    sub.add_parser("cleanup", help="hapus PDF pratinjau kedaluwarsa, log render lama, sesi & token lama")
    sub.add_parser("check-config", help="periksa konfigurasi produksi (keluar 1 bila ada masalah)")
    sub.add_parser("generate-keys", help="buat DOCUMENT_ENCRYPTION_KEYS dan LEDGER_SIGNING_KEY baru")
    sub.add_parser("security-migrate", help="enkripsi dokumen/revisi lama dan catat riwayat lama ke buku besar")
    sub.add_parser("ledger-verify", help="periksa keutuhan rantai buku besar (keluar 1 bila rusak)")
    sub.add_parser("ledger-anchor", help="cap waktu blok teratas ke Bitcoin (OpenTimestamps) sekarang")
    args = parser.parse_args(argv)

    if args.cmd == "generate-keys":
        from app.core.crypto import generate_secret

        print("# Simpan di .env produksi (rahasia; cadangkan terpisah dari backup database).")
        print("# Kunci enkripsi yang hilang = dokumen tidak bisa dibuka lagi.")
        print(f"DOCUMENT_ENCRYPTION_KEYS={generate_secret()}")
        print(f"LEDGER_SIGNING_KEY={generate_secret()}")
        return 0
    if args.cmd in ("security-migrate", "ledger-verify", "ledger-anchor"):
        from app.modules.ledger import service as ledger_service
        from app.modules.ledger.migrate import security_migrate

        with Session(get_engine()) as db, db.begin():
            if args.cmd == "security-migrate":
                out = security_migrate(db)
                print(json.dumps(out, indent=2))
                return 0
            if args.cmd == "ledger-anchor":
                a = ledger_service.anchor_head(db, get_settings(), force=True)
                print(f"dicap: blok #{a.block_seq} ke {a.calendar}" if a else "tidak ada blok baru / gagal (lihat log)")
                return 0
            r = ledger_service.verify_chain(db)
            print(f"{r.blocks} blok, teratas #{r.head_seq} {r.head_hash or ''}")
            print("rantai UTUH" if r.ok else f"RANTAI RUSAK: {r.problem}")
            return 0 if r.ok else 1

    if args.cmd == "check-config":
        problems = get_settings().production_problems()
        for msg in problems:
            print(f"- {msg}", file=sys.stderr)
        print("konfigurasi produksi OK" if not problems else f"{len(problems)} masalah", file=sys.stderr)
        return 1 if problems else 0
    if args.cmd == "cleanup":
        from app.core.storage import get_storage
        from app.modules.ops.cleanup import run_cleanup

        with Session(get_engine()) as db:  # run_cleanup commit per batch
            print(json.dumps(run_cleanup(db, get_storage(), get_settings()).as_dict()))
        return 0

    with Session(get_engine()) as db, db.begin():
        try:
            if args.cmd == "create-superadmin":
                password = os.environ.get("USK_ADMIN_PASSWORD") or getpass.getpass("Password: ")
                user = create_superadmin(db, args.email, args.name, password)
                print(f"super_admin aktif: {user.email} ({user.id})")
            elif args.cmd == "seed-org":
                created = seed_org(db, json.loads(args.file.read_text(encoding="utf-8")))
                print("\n".join(f"dibuat: {c}" for c in created) or "tidak ada perubahan")
            elif args.cmd == "seed-assets":
                created = seed_assets(db)
                print("\n".join(f"dibuat: {c}" for c in created) or "tidak ada perubahan")
            else:
                from app.seed_fmipa import seed_fh, seed_fkg, seed_fkp, seed_fmipa, seed_fp, seed_ft

                created = {"seed-fkp": seed_fkp, "seed-fh": seed_fh, "seed-ft": seed_ft,
                           "seed-fkg": seed_fkg, "seed-fp": seed_fp}.get(args.cmd, seed_fmipa)(db)
                print("\n".join(f"dibuat: {c}" for c in created) or "tidak ada perubahan")
        except (AppError, RuntimeError) as e:
            if isinstance(e, RuntimeError):
                print(f"Gagal: {e}", file=sys.stderr)
                return 1
            print(f"Gagal: {e.message}", file=sys.stderr)
            for d in e.details or []:
                print(f"  - {d}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
