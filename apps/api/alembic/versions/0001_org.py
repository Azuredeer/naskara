"""Organisasi: universities, faculties, departments, study_programs, document_types

Revision ID: 0001
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

from app.core.ids import uuid7

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

degree_level = pg.ENUM("D3", "S1", "S2", "S3", name="degree_level", create_type=False)
scope_type = pg.ENUM("global", "university", "faculty", "study_program", name="scope_type", create_type=False)

# Sama dengan enum document_type di packages/schemas/template.schema.json.
DOCUMENT_TYPES = [
    ("undergraduate_thesis", "Tugas Akhir (S1)"),
    ("undergraduate_thesis_proposal", "Proposal Tugas Akhir (S1)"),
    ("masters_thesis", "Tesis (S2)"),
]


def _id() -> sa.Column:
    return sa.Column("id", sa.Uuid, primary_key=True)


def _created() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    bind = op.get_bind()
    degree_level.create(bind)
    scope_type.create(bind)

    op.create_table(
        "universities", _id(),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        _created(),
        sa.UniqueConstraint("code", name="uq_universities_code"),
    )
    op.create_table(
        "faculties", _id(),
        sa.Column("university_id", sa.Uuid, sa.ForeignKey("universities.id", ondelete="RESTRICT",
                  name="fk_faculties_university_id_universities"), nullable=False),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        _created(),
        sa.UniqueConstraint("university_id", "code", name="uq_faculties_university_id_code"),
    )
    op.create_table(
        "departments", _id(),
        sa.Column("faculty_id", sa.Uuid, sa.ForeignKey("faculties.id", ondelete="RESTRICT",
                  name="fk_departments_faculty_id_faculties"), nullable=False),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        _created(),
        sa.UniqueConstraint("faculty_id", "code", name="uq_departments_faculty_id_code"),
    )
    op.create_table(
        "study_programs", _id(),
        sa.Column("faculty_id", sa.Uuid, sa.ForeignKey("faculties.id", ondelete="RESTRICT",
                  name="fk_study_programs_faculty_id_faculties"), nullable=False),
        sa.Column("department_id", sa.Uuid, sa.ForeignKey("departments.id", ondelete="RESTRICT",
                  name="fk_study_programs_department_id_departments")),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("degree_level", degree_level, nullable=False),
        sa.Column("degree_title", sa.Text),
        _created(),
        sa.UniqueConstraint("faculty_id", "code", name="uq_study_programs_faculty_id_code"),
    )
    op.create_table(
        "document_types", _id(),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        _created(),
        sa.UniqueConstraint("code", name="uq_document_types_code"),
    )
    dt = sa.table("document_types", sa.column("id", sa.Uuid), sa.column("code", sa.Text), sa.column("name", sa.Text))
    op.bulk_insert(dt, [{"id": uuid7(), "code": c, "name": n} for c, n in DOCUMENT_TYPES])


def downgrade() -> None:
    for t in ("document_types", "study_programs", "departments", "faculties", "universities"):
        op.drop_table(t)
    bind = op.get_bind()
    scope_type.drop(bind)
    degree_level.drop(bind)
