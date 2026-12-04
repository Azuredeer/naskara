import uuid

from sqlalchemy import ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, CreatedAt
from app.core.enums import DegreeLevel, pg_enum
from app.core.ids import uuid7


class University(CreatedAt, Base):
    __tablename__ = "universities"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)

    faculties: Mapped[list["Faculty"]] = relationship(back_populates="university", order_by="Faculty.code")


class Faculty(CreatedAt, Base):
    __tablename__ = "faculties"
    __table_args__ = (UniqueConstraint("university_id", "code"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    university_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("universities.id", ondelete="RESTRICT"))
    code: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)

    university: Mapped[University] = relationship(back_populates="faculties")


class Department(CreatedAt, Base):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("faculty_id", "code"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    faculty_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("faculties.id", ondelete="RESTRICT"))
    code: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)


class StudyProgram(CreatedAt, Base):
    __tablename__ = "study_programs"
    __table_args__ = (UniqueConstraint("faculty_id", "code"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    faculty_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("faculties.id", ondelete="RESTRICT"))
    department_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("departments.id", ondelete="RESTRICT"))
    code: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    degree_level: Mapped[DegreeLevel] = mapped_column(pg_enum(DegreeLevel, "degree_level"))
    degree_title: Mapped[str | None] = mapped_column(Text)


class DocumentType(CreatedAt, Base):
    __tablename__ = "document_types"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
