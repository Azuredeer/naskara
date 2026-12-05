from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import DbSession
from app.core.deps import Principal, current_principal, require_role
from app.core.enums import AppRole
from app.modules.org import schemas, service
from app.modules.org.models import DocumentType

router = APIRouter(tags=["org"])
admin = require_role(AppRole.super_admin)


@router.get("/org", response_model=schemas.OrgTree)
def org_tree(_: Principal = Depends(current_principal), db: Session = DbSession) -> schemas.OrgTree:
    return service.tree(db)


@router.get("/org/public", response_model=schemas.OrgTree)
def public_org_tree(db: Session = DbSession) -> schemas.OrgTree:
    """Tanpa login: daftar kampus/fakultas/prodi untuk form pendaftaran (data publik, tanpa data pengguna)."""
    return service.tree(db)


@router.get("/document-types", response_model=list[schemas.DocumentTypeOut])
def document_types(_: Principal = Depends(current_principal), db: Session = DbSession) -> list:
    return list(db.scalars(select(DocumentType).order_by(DocumentType.code)))


@router.post("/admin/universities", response_model=schemas.UniversityOut, status_code=status.HTTP_201_CREATED)
def create_university(body: schemas.UniversityIn, p: Principal = Depends(admin), db: Session = DbSession):
    return service.create_university(db, body, p.user.id)


@router.post("/admin/faculties", response_model=schemas.FacultyOut, status_code=status.HTTP_201_CREATED)
def create_faculty(body: schemas.FacultyIn, p: Principal = Depends(admin), db: Session = DbSession):
    return service.create_faculty(db, body, p.user.id)


@router.post("/admin/departments", response_model=schemas.DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(body: schemas.DepartmentIn, p: Principal = Depends(admin), db: Session = DbSession):
    return service.create_department(db, body, p.user.id)


@router.post("/admin/study-programs", response_model=schemas.StudyProgramOut,
             status_code=status.HTTP_201_CREATED)
def create_study_program(body: schemas.StudyProgramIn, p: Principal = Depends(admin),
                         db: Session = DbSession):
    return service.create_study_program(db, body, p.user.id)
