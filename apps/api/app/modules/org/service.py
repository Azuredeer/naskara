import uuid
from typing import TypeVar

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.db import Base
from app.core.errors import AppError, Conflict, NotFound
from app.modules.audit.service import record
from app.modules.org import schemas
from app.modules.org.models import Department, Faculty, StudyProgram, University

T = TypeVar("T", bound=Base)


def _require(db: Session, model: type[T], id_: uuid.UUID | None, label: str) -> T | None:
    if id_ is None:
        return None
    obj = db.get(model, id_)
    if obj is None:
        raise NotFound(f"{label} tidak ditemukan.")
    return obj


def _insert(db: Session, obj: T, actor_id: uuid.UUID, entity: str) -> T:
    try:
        with db.begin_nested():
            db.add(obj)
            db.flush()
    except IntegrityError as e:
        raise Conflict(f"Kode {entity} sudah dipakai di induk yang sama.", code="duplicate_code") from e
    record(db, action=f"org.{entity}_created", entity_type=entity, entity_id=obj.id,  # type: ignore[attr-defined]
           actor_id=actor_id, code=obj.code)  # type: ignore[attr-defined]
    return obj


def create_university(db: Session, body: schemas.UniversityIn, actor_id: uuid.UUID) -> University:
    return _insert(db, University(code=body.code, name=body.name), actor_id, "university")


def create_faculty(db: Session, body: schemas.FacultyIn, actor_id: uuid.UUID) -> Faculty:
    _require(db, University, body.university_id, "Universitas")
    return _insert(db, Faculty(**body.model_dump()), actor_id, "faculty")


def create_department(db: Session, body: schemas.DepartmentIn, actor_id: uuid.UUID) -> Department:
    _require(db, Faculty, body.faculty_id, "Fakultas")
    return _insert(db, Department(**body.model_dump()), actor_id, "department")


def create_study_program(db: Session, body: schemas.StudyProgramIn, actor_id: uuid.UUID) -> StudyProgram:
    _require(db, Faculty, body.faculty_id, "Fakultas")
    dep = _require(db, Department, body.department_id, "Departemen")
    if dep is not None and dep.faculty_id != body.faculty_id:
        raise AppError("Departemen tidak berada di fakultas yang sama.", code="department_faculty_mismatch",
                       status_code=422)
    return _insert(db, StudyProgram(**body.model_dump()), actor_id, "study_program")


def tree(db: Session) -> schemas.OrgTree:
    def all_(model: type[Base]) -> list:
        return list(db.scalars(select(model).order_by(model.code)))  # type: ignore[attr-defined]

    return schemas.OrgTree(
        universities=[schemas.UniversityOut.model_validate(x) for x in all_(University)],
        faculties=[schemas.FacultyOut.model_validate(x) for x in all_(Faculty)],
        departments=[schemas.DepartmentOut.model_validate(x) for x in all_(Department)],
        study_programs=[schemas.StudyProgramOut.model_validate(x) for x in all_(StudyProgram)],
    )
