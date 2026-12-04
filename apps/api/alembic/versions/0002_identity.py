"""Identitas & akses: users, sessions, role_assignments, audit_logs (+ trigger append-only)

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

user_status = pg.ENUM("pending", "active", "disabled", name="user_status", create_type=False)
app_role = pg.ENUM("student", "reviewer", "template_admin", "template_approver", "super_admin",
                   name="app_role", create_type=False)
scope_type = pg.ENUM(name="scope_type", create_type=False)

# Fungsi trigger generik untuk tabel append-only (C7). Dipakai lagi oleh document_revisions di M4.
REJECT_MUTATION = """
CREATE FUNCTION usk_reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'tabel % bersifat append-only: % tidak diizinkan', TG_TABLE_NAME, TG_OP
    USING ERRCODE = 'restrict_violation';
END;
$$;
"""


def upgrade() -> None:
    bind = op.get_bind()
    user_status.create(bind)
    app_role.create(bind)

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("email", sa.Text, nullable=False),
        sa.Column("password_hash", sa.Text),
        sa.Column("display_name", sa.Text, nullable=False),
        sa.Column("student_id", sa.Text),
        sa.Column("study_program_id", sa.Uuid, sa.ForeignKey("study_programs.id", ondelete="SET NULL",
                  name="fk_users_study_program_id_study_programs")),
        sa.Column("status", user_status, nullable=False, server_default="active"),
        sa.Column("external_provider", sa.Text),
        sa.Column("external_subject", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        # Akun lokal wajib punya password; akun SSO wajib punya identitas eksternal.
        sa.CheckConstraint("password_hash IS NOT NULL OR external_provider IS NOT NULL",
                           name="ck_users_has_credential"),
        sa.CheckConstraint("(external_provider IS NULL) = (external_subject IS NULL)",
                           name="ck_users_external_pair"),
    )
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True)
    op.create_index("uq_users_external", "users", ["external_provider", "external_subject"], unique=True,
                    postgresql_where=sa.text("external_provider IS NOT NULL"))

    op.create_table(
        "sessions",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id", ondelete="CASCADE",
                  name="fk_sessions_user_id_users"), nullable=False),
        sa.Column("csrf_token_hash", sa.Text, nullable=False),
        sa.Column("ip", pg.INET),
        sa.Column("user_agent", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_sessions_user_id_active", "sessions", ["user_id"],
                    postgresql_where=sa.text("revoked_at IS NULL"))

    op.create_table(
        "role_assignments",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id", ondelete="CASCADE",
                  name="fk_role_assignments_user_id_users"), nullable=False),
        sa.Column("role", app_role, nullable=False),
        sa.Column("scope_type", scope_type, nullable=False),
        sa.Column("scope_id", sa.Uuid),
        sa.Column("granted_by", sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL",
                  name="fk_role_assignments_granted_by_users")),
        sa.Column("granted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("(scope_type = 'global') = (scope_id IS NULL)",
                           name="ck_role_assignments_scope_consistent"),  # C10
    )
    op.create_index(  # C13
        "uq_role_assignments_active", "role_assignments",
        ["user_id", "role", "scope_type",
         sa.text("COALESCE(scope_id, '00000000-0000-0000-0000-000000000000'::uuid)")],
        unique=True, postgresql_where=sa.text("revoked_at IS NULL"),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True),
        sa.Column("actor_id", sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL",
                  name="fk_audit_logs_actor_id_users")),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("entity_type", sa.Text, nullable=False),
        sa.Column("entity_id", sa.Uuid),
        sa.Column("metadata", pg.JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("ip", pg.INET),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_audit_logs_entity", "audit_logs",
                    ["entity_type", "entity_id", sa.text("created_at DESC")])

    op.execute(REJECT_MUTATION)
    # C7. Catatan: ON DELETE SET NULL dari users juga akan ditolak, sehingga user yang pernah
    # beraktivitas tidak dapat dihapus permanen; gunakan status 'disabled'.
    op.execute("CREATE TRIGGER audit_logs_append_only BEFORE UPDATE OR DELETE ON audit_logs "
               "FOR EACH ROW EXECUTE FUNCTION usk_reject_mutation()")
    op.execute("CREATE TRIGGER audit_logs_no_truncate BEFORE TRUNCATE ON audit_logs "
               "FOR EACH STATEMENT EXECUTE FUNCTION usk_reject_mutation()")


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.execute("DROP FUNCTION usk_reject_mutation()")
    op.drop_table("role_assignments")
    op.drop_table("sessions")
    op.drop_table("users")
    bind = op.get_bind()
    app_role.drop(bind)
    user_status.drop(bind)
