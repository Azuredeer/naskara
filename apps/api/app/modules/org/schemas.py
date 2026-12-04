import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import DegreeLevel

CODE = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9-]+$")
NAME = Field(min_length=1, max_length=200)


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    code: str
    name: str


class UniversityIn(BaseModel):
    code: str = CODE
    name: str = NAME


class FacultyIn(BaseModel):
    university_id: uuid.UUID
    code: str = CODE
    name: str = NAME


class DepartmentIn(BaseModel):
    faculty_id: uuid.UUID
    code: str = CODE
    name: str = NAME


class StudyProgramIn(BaseModel):
    faculty_id: uuid.UUID
    department_id: uuid.UUID | None = None
    code: str = CODE
    name: str = NAME
    degree_level: DegreeLevel
    degree_title: str | None = Field(default=None, max_length=200)


class UniversityOut(_Out):
    pass


class FacultyOut(_Out):
    university_id: uuid.UUID


class DepartmentOut(_Out):
    faculty_id: uuid.UUID


class StudyProgramOut(_Out):
    faculty_id: uuid.UUID
    department_id: uuid.UUID | None
    degree_level: DegreeLevel
    degree_title: str | None


class DocumentTypeOut(_Out):
    pass


class OrgTree(BaseModel):
    universities: list[UniversityOut]
    faculties: list[FacultyOut]
    departments: list[DepartmentOut]
    study_programs: list[StudyProgramOut]
