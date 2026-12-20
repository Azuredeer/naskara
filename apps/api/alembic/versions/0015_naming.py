"""Penamaan lengkap pedoman & template "[Fakultas] - [Universitas]" + fakultas FKP USK

Hanya mengubah data yang ada (aman bila baris tidak ada):
- Fakultas Kelautan dan Perikanan (FKP) dibuat di bawah USK bila belum ada.
- Pedoman FKP-USK yang diunggah dengan cakupan universitas dipindah ke cakupan fakultas FKP.
- Judul pedoman FMIPA-USK-2024 dan FKP-USK, serta nama template FMIPA-USK-2024-TA-EMPIRIS, memakai nama lengkap.

Revision ID: 0015
Revises: 0014
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0015'
down_revision: str | None = '0014'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FMIPA = "Fakultas Matematika dan Ilmu Pengetahuan Alam - Universitas Syiah Kuala"
FKP = "Fakultas Kelautan dan Perikanan - Universitas Syiah Kuala"


def upgrade() -> None:
    op.execute("""
        INSERT INTO faculties (id, university_id, code, name)
        SELECT gen_random_uuid(), u.id, 'FKP', 'Fakultas Kelautan dan Perikanan'
        FROM universities u WHERE u.code = 'USK'
          AND NOT EXISTS (SELECT 1 FROM faculties f WHERE f.university_id = u.id AND f.code = 'FKP')
    """)
    op.execute("""
        UPDATE guidelines g SET scope_type = 'faculty', scope_id = f.id
        FROM faculties f JOIN universities u ON u.id = f.university_id
        WHERE g.code = 'FKP-USK' AND g.scope_type = 'university' AND u.code = 'USK' AND f.code = 'FKP'
    """)
    for sql, value in (
        ("UPDATE guidelines SET title = :v WHERE code = 'FMIPA-USK-2024'", FMIPA),
        ("UPDATE guidelines SET title = :v WHERE code = 'FKP-USK'", FKP),
        ("UPDATE templates SET name = :v WHERE code = 'FMIPA-USK-2024-TA-EMPIRIS'", f"Laporan Tugas Akhir (S1) — {FMIPA}"),
    ):
        op.execute(sa.text(sql).bindparams(v=value))


def downgrade() -> None:
    op.execute("UPDATE guidelines SET title = 'Panduan Tugas Akhir dan Tesis FMIPA USK 2024' "
               "WHERE code = 'FMIPA-USK-2024'")
    op.execute("UPDATE templates SET name = 'Laporan Tugas Akhir (S1) — Penelitian Empiris — FMIPA USK 2024 (DRAF)' "
               "WHERE code = 'FMIPA-USK-2024-TA-EMPIRIS'")
