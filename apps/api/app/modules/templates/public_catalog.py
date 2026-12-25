"""Katalog template publik: daftar template terbit per universitas → fakultas → prodi.

Dapat dibuka tanpa login (calon pengguna melihat kampus/prodi yang sudah didukung). Hanya nama, jenis dokumen,
versi, dan tanggal terbit yang ditampilkan — isi aturan dan struktur template tidak dibuka di sini.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import ScopeType, VersionStatus
from app.modules.org.models import DocumentType, Faculty, StudyProgram, University
from app.modules.templates.models import Template, TemplateVersion


def _org(u: University | None) -> dict[str, Any] | None:
    return {"id": str(u.id), "code": u.code, "name": u.name} if u else None


def public_catalog(db: Session) -> list[dict[str, Any]]:
    rows = db.execute(
        select(TemplateVersion, Template, DocumentType)
        .join(Template, Template.id == TemplateVersion.template_id)
        .join(DocumentType, DocumentType.id == Template.document_type_id)
        .where(TemplateVersion.status == VersionStatus.published, Template.is_base.is_(False))
        .order_by(Template.name, TemplateVersion.published_at.desc())
    ).all()
    # Prodi yang sudah punya template terbit sendiri per jenis dokumen: tidak dicantumkan di bawah template umum
    # fakultas untuk jenis dokumen itu (template umum = untuk prodi yang belum punya panduan sendiri).
    own = {(t.scope_id, t.document_type_id) for _, t, _ in rows if t.scope_type == ScopeType.study_program}
    seen: set = set()
    out = []
    for v, t, dt in rows:
        if t.id in seen:          # hanya versi terbit terbaru per template
            continue
        seen.add(t.id)
        university = faculty = program = None
        if t.scope_type == ScopeType.study_program and t.scope_id:
            program = db.get(StudyProgram, t.scope_id)
            faculty = db.get(Faculty, program.faculty_id) if program else None
        elif t.scope_type == ScopeType.faculty and t.scope_id:
            faculty = db.get(Faculty, t.scope_id)
        if faculty:
            university = db.get(University, faculty.university_id)
        elif t.scope_type == ScopeType.university and t.scope_id:
            university = db.get(University, t.scope_id)
        # Prodi yang memakai template ini: satu prodi (scope prodi) atau prodi di fakultas tanpa template sendiri.
        if program:
            programs = [program]
        elif faculty:
            programs = [p for p in db.scalars(select(StudyProgram).where(StudyProgram.faculty_id == faculty.id)
                                              .order_by(StudyProgram.degree_level.desc(), StudyProgram.name))
                        if (p.id, t.document_type_id) not in own]
        else:
            programs = []
        out.append({
            "version_id": str(v.id),
            "name": t.name,
            "version": v.version,
            "document_type": {"code": dt.code, "name": dt.name},
            "variant": t.variant,
            "published_at": v.published_at.isoformat() if v.published_at else None,
            "scope_type": t.scope_type.value,
            "university": _org(university),
            "faculty": _org(faculty),
            "study_program": _org(program),
            "programs": [{"name": p.name, "level": p.degree_level.value} for p in programs],
        })
    return out
