"""Template: templates, template_versions, template_version_rules, extends, approvals + trigger C1/C2/C9

Revision ID: 0005
Revises: 0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ENUMS = [
    postgresql.ENUM("active", "archived", name="template_status"),
    postgresql.ENUM("draft", "in_review", "published", "archived", name="version_status"),
    postgresql.ENUM("approve", "request_changes", "reject", name="approval_decision"),
]

# C1: isi versi non-draft beku. Kolom yang boleh berubah per status:
#   draft      -> apa saja, kecuali langsung ke published (wajib lewat in_review)
#   in_review  -> status, waktu/pelaku publish & submit, snapshot (hanya saat menjadi published)
#   published  -> hanya status -> archived (+ archived_at)
#   archived   -> tidak ada
VERSION_GUARD = """
CREATE FUNCTION usk_template_version_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  workflow_cols text[] := ARRAY['status', 'submitted_at', 'published_by', 'published_at', 'archived_at',
                                'resolved_config_json', 'resolution_trace_json', 'content_hash'];
BEGIN
  IF TG_OP = 'DELETE' THEN
    IF OLD.status <> 'draft' THEN
      RAISE EXCEPTION 'versi template berstatus % tidak dapat dihapus', OLD.status USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN OLD;
  END IF;

  IF OLD.status = 'draft' THEN
    IF NEW.status = 'published' THEN
      RAISE EXCEPTION 'versi draft harus melalui in_review sebelum published' USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
  ELSIF OLD.status = 'in_review' THEN
    IF (to_jsonb(NEW) - workflow_cols) IS DISTINCT FROM (to_jsonb(OLD) - workflow_cols) THEN
      RAISE EXCEPTION 'isi versi template in_review tidak dapat diubah' USING ERRCODE = 'restrict_violation';
    END IF;
    IF NEW.status <> 'published' AND (NEW.resolved_config_json IS DISTINCT FROM OLD.resolved_config_json
        OR NEW.content_hash IS DISTINCT FROM OLD.content_hash) THEN
      RAISE EXCEPTION 'snapshot hanya diisi saat publish' USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
  ELSIF OLD.status = 'published' THEN
    IF NEW.status NOT IN ('published', 'archived')
       OR (to_jsonb(NEW) - ARRAY['status', 'archived_at']) IS DISTINCT FROM (to_jsonb(OLD) - ARRAY['status', 'archived_at']) THEN
      RAISE EXCEPTION 'versi template published tidak dapat diubah (hanya boleh diarsipkan)'
        USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
  ELSE
    IF to_jsonb(NEW) IS DISTINCT FROM to_jsonb(OLD) THEN
      RAISE EXCEPTION 'versi template archived tidak dapat diubah' USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
  END IF;
END;
$$;
"""

# C2: nilai aturan & daftar induk hanya bisa diubah selama versi masih draft.
# TG_ARGV[0] = nama kolom yang menunjuk versi.
CHILD_GUARD = """
CREATE FUNCTION usk_template_version_child_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  row_data jsonb := CASE WHEN TG_OP = 'DELETE' THEN to_jsonb(OLD) ELSE to_jsonb(NEW) END;
  v_status version_status;
BEGIN
  SELECT status INTO v_status FROM template_versions WHERE id = (row_data ->> TG_ARGV[0])::uuid;
  -- v_status NULL: versi induk sedang dihapus (cascade dari draft) -> izinkan.
  IF v_status IS NOT NULL AND v_status <> 'draft' THEN
    RAISE EXCEPTION '% hanya dapat diubah saat versi template berstatus draft (sekarang %)', TG_TABLE_NAME, v_status
      USING ERRCODE = 'restrict_violation';
  END IF;
  IF TG_OP = 'UPDATE' AND (to_jsonb(OLD) ->> TG_ARGV[0]) IS DISTINCT FROM (row_data ->> TG_ARGV[0]) THEN
    RAISE EXCEPTION 'baris % tidak boleh dipindah ke versi lain', TG_TABLE_NAME USING ERRCODE = 'restrict_violation';
  END IF;
  RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
END;
$$;
"""

# C9 + keputusan review hanya untuk versi in_review.
APPROVAL_GUARD = """
CREATE FUNCTION usk_template_approval_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v template_versions%ROWTYPE;
BEGIN
  SELECT * INTO v FROM template_versions WHERE id = NEW.template_version_id;
  IF v.status <> 'in_review' THEN
    RAISE EXCEPTION 'review hanya untuk versi in_review (sekarang %)', v.status USING ERRCODE = 'restrict_violation';
  END IF;
  IF v.created_by IS NOT NULL AND v.created_by = NEW.reviewer_id THEN
    RAISE EXCEPTION 'pembuat versi tidak boleh me-review versinya sendiri' USING ERRCODE = 'restrict_violation';
  END IF;
  RETURN NEW;
END;
$$;
"""

TRIGGERS = [
    "CREATE TRIGGER template_versions_guard BEFORE UPDATE OR DELETE ON template_versions "
    "FOR EACH ROW EXECUTE FUNCTION usk_template_version_guard()",
    "CREATE TRIGGER template_version_rules_guard BEFORE INSERT OR UPDATE OR DELETE ON template_version_rules "
    "FOR EACH ROW EXECUTE FUNCTION usk_template_version_child_guard('template_version_id')",
    "CREATE TRIGGER template_version_extends_guard BEFORE INSERT OR UPDATE OR DELETE ON template_version_extends "
    "FOR EACH ROW EXECUTE FUNCTION usk_template_version_child_guard('child_version_id')",
    "CREATE TRIGGER template_approvals_guard BEFORE INSERT ON template_approvals "
    "FOR EACH ROW EXECUTE FUNCTION usk_template_approval_guard()",
    # Riwayat review tidak diubah; baris ikut terhapus hanya bila versi draft-nya dihapus.
    "CREATE TRIGGER template_approvals_no_update BEFORE UPDATE ON template_approvals "
    "FOR EACH ROW EXECUTE FUNCTION usk_reject_mutation()",
]


def upgrade() -> None:
    for e in ENUMS:
        e.create(op.get_bind())
    op.create_table('templates',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('scope_type', postgresql.ENUM('global', 'university', 'faculty', 'study_program', name='scope_type', create_type=False), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=True),
    sa.Column('document_type_id', sa.Uuid(), nullable=False),
    sa.Column('variant', sa.Text(), nullable=True),
    sa.Column('is_base', sa.Boolean(), nullable=False),
    sa.Column('status', postgresql.ENUM('active', 'archived', name='template_status', create_type=False), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(scope_type = 'global') = (scope_id IS NULL)", name=op.f('ck_templates_scope_consistent')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_templates_created_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['document_type_id'], ['document_types.id'], name=op.f('fk_templates_document_type_id_document_types'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_templates')),
    sa.UniqueConstraint('code', name=op.f('uq_templates_code'))
    )
    op.create_index('ix_templates_scope', 'templates', ['scope_type', 'scope_id', 'document_type_id'], unique=False)
    op.create_table('template_versions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('template_id', sa.Uuid(), nullable=False),
    sa.Column('version', sa.Text(), nullable=False),
    sa.Column('status', postgresql.ENUM('draft', 'in_review', 'published', 'archived', name='version_status', create_type=False), nullable=False),
    sa.Column('schema_version', sa.Text(), nullable=False),
    sa.Column('registry_version', sa.Text(), nullable=False),
    sa.Column('layout_pack_name', sa.Text(), nullable=False),
    sa.Column('layout_pack_version', sa.Text(), nullable=False),
    sa.Column('structure_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('resolved_config_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('resolution_trace_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('content_hash', sa.Text(), nullable=True),
    sa.Column('is_dummy', sa.Boolean(), nullable=False),
    sa.Column('based_on_version_id', sa.Uuid(), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('published_by', sa.Uuid(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status <> 'published' OR (resolved_config_json IS NOT NULL AND published_at IS NOT NULL AND published_by IS NOT NULL)", name=op.f('ck_template_versions_published_complete')),
    sa.CheckConstraint("version ~ '^[0-9]+\\.[0-9]+\\.[0-9]+$'", name=op.f('ck_template_versions_semver')),
    sa.CheckConstraint('published_at IS NULL OR (resolved_config_json IS NOT NULL AND content_hash IS NOT NULL)', name=op.f('ck_template_versions_published_frozen')),
    sa.CheckConstraint('published_by IS NULL OR created_by IS NULL OR published_by <> created_by', name=op.f('ck_template_versions_publisher_not_creator')),
    sa.ForeignKeyConstraint(['based_on_version_id'], ['template_versions.id'], name=op.f('fk_template_versions_based_on_version_id_template_versions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_template_versions_created_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['published_by'], ['users.id'], name=op.f('fk_template_versions_published_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['template_id'], ['templates.id'], name=op.f('fk_template_versions_template_id_templates'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_template_versions')),
    sa.UniqueConstraint('template_id', 'version', name=op.f('uq_template_versions_template_id_version'))
    )
    op.create_index('ix_template_versions_template_id_status', 'template_versions', ['template_id', 'status'], unique=False)
    op.create_table('template_approvals',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('template_version_id', sa.Uuid(), nullable=False),
    sa.Column('reviewer_id', sa.Uuid(), nullable=False),
    sa.Column('decision', postgresql.ENUM('approve', 'request_changes', 'reject', name='approval_decision', create_type=False), nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('decided_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['reviewer_id'], ['users.id'], name=op.f('fk_template_approvals_reviewer_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['template_version_id'], ['template_versions.id'], name=op.f('fk_template_approvals_template_version_id_template_versions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_template_approvals'))
    )
    op.create_index('ix_template_approvals_version', 'template_approvals', ['template_version_id', sa.literal_column('decided_at DESC')], unique=False)
    op.create_table('template_version_extends',
    sa.Column('child_version_id', sa.Uuid(), nullable=False),
    sa.Column('parent_version_id', sa.Uuid(), nullable=False),
    sa.Column('priority', sa.Integer(), nullable=False),
    sa.CheckConstraint('child_version_id <> parent_version_id', name=op.f('ck_template_version_extends_not_self')),
    sa.ForeignKeyConstraint(['child_version_id'], ['template_versions.id'], name=op.f('fk_template_version_extends_child_version_id_template_versions'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['parent_version_id'], ['template_versions.id'], name=op.f('fk_template_version_extends_parent_version_id_template_versions'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('child_version_id', 'parent_version_id', name=op.f('pk_template_version_extends'))
    )
    op.create_table('template_version_rules',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('template_version_id', sa.Uuid(), nullable=False),
    sa.Column('rule_key', sa.Text(), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('status', postgresql.ENUM('unknown', 'extracted', 'verified', 'approved', 'deprecated', 'dummy', name='rule_status', create_type=False), nullable=False),
    sa.Column('guideline_rule_id', sa.Uuid(), nullable=True),
    sa.Column('inherited_from_version_id', sa.Uuid(), nullable=True),
    sa.Column('override_reason', sa.Text(), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.CheckConstraint("status IN ('unknown', 'dummy', 'deprecated') OR guideline_rule_id IS NOT NULL", name=op.f('ck_template_version_rules_status_needs_source')),
    sa.CheckConstraint("value IS NOT NULL OR status IN ('unknown', 'deprecated')", name=op.f('ck_template_version_rules_null_is_unknown')),
    sa.ForeignKeyConstraint(['guideline_rule_id'], ['guideline_rules.id'], name=op.f('fk_template_version_rules_guideline_rule_id_guideline_rules'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['inherited_from_version_id'], ['template_versions.id'], name=op.f('fk_template_version_rules_inherited_from_version_id_template_versions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['template_version_id'], ['template_versions.id'], name=op.f('fk_template_version_rules_template_version_id_template_versions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_template_version_rules')),
    sa.UniqueConstraint('template_version_id', 'rule_key', name=op.f('uq_template_version_rules_template_version_id_rule_key'))
    )
    op.create_index('ix_template_version_rules_guideline_rule_id', 'template_version_rules', ['guideline_rule_id'], unique=False)

    op.execute(VERSION_GUARD)
    op.execute(CHILD_GUARD)
    op.execute(APPROVAL_GUARD)
    for t in TRIGGERS:
        op.execute(t)


def downgrade() -> None:
    for t in ("template_version_rules", "template_version_extends", "template_approvals", "template_versions",
              "templates"):
        op.drop_table(t)
    for f in ("usk_template_approval_guard", "usk_template_version_child_guard", "usk_template_version_guard"):
        op.execute(f"DROP FUNCTION {f}()")
    for e in reversed(ENUMS):
        e.drop(op.get_bind())
