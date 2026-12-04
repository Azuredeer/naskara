"""Aturan integritas di level database (ERD §5): tetap berlaku walau service dilewati."""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.core.ids import uuid7


def _user(conn, email="u@example.ac.id") -> uuid.UUID:
    uid = uuid7()
    conn.execute(text("INSERT INTO users (id, email, password_hash, display_name) VALUES (:i, :e, 'x', 'U')"),
                 {"i": uid, "e": email})
    return uid


def test_audit_log_is_append_only(connection):
    connection.execute(text("INSERT INTO audit_logs (action, entity_type) VALUES ('t', 't')"))
    for stmt in ("UPDATE audit_logs SET action = 'x'", "DELETE FROM audit_logs", "TRUNCATE audit_logs"):
        sp = connection.begin_nested()
        with pytest.raises(DBAPIError, match="append-only"):
            connection.execute(text(stmt))
        sp.rollback()


def test_scope_consistency_c10(connection):
    uid = _user(connection)
    for scope_type, scope_id in (("global", uuid7()), ("faculty", None)):
        sp = connection.begin_nested()
        with pytest.raises(IntegrityError, match="scope_consistent"):
            connection.execute(text("INSERT INTO role_assignments (id, user_id, role, scope_type, scope_id) "
                                    "VALUES (:i, :u, 'reviewer', :t, :s)"),
                               {"i": uuid7(), "u": uid, "t": scope_type, "s": scope_id})
        sp.rollback()


def test_unique_active_role_c13(connection):
    uid = _user(connection)
    ins = text("INSERT INTO role_assignments (id, user_id, role, scope_type, revoked_at) "
               "VALUES (:i, :u, 'reviewer', 'global', :r)")
    connection.execute(ins, {"i": uuid7(), "u": uid, "r": None})
    sp = connection.begin_nested()
    with pytest.raises(IntegrityError, match="uq_role_assignments_active"):
        connection.execute(ins, {"i": uuid7(), "u": uid, "r": None})
    sp.rollback()
    connection.execute(text("UPDATE role_assignments SET revoked_at = now()"))
    connection.execute(ins, {"i": uuid7(), "u": uid, "r": None})  # boleh diberikan lagi setelah dicabut


def test_email_unique_ignoring_case(connection):
    _user(connection, "Sama@Example.ac.id")
    with pytest.raises(IntegrityError, match="uq_users_email_lower"):
        _user(connection, "sama@example.ac.id")


def test_user_needs_credential(connection):
    with pytest.raises(IntegrityError, match="has_credential"):
        connection.execute(text("INSERT INTO users (id, email, display_name) VALUES (:i, 'n@example.ac.id', 'N')"),
                           {"i": uuid7()})


def test_stored_file_checksum_format(connection):
    with pytest.raises(IntegrityError, match="sha256_hex"):
        connection.execute(text("INSERT INTO stored_files (id, bucket, storage_key, purpose, mime_type, size_bytes, "
                                "sha256) VALUES (:i, 'b', 'k', 'render_pdf', 'application/pdf', 1, 'bukan-hex')"),
                           {"i": uuid7()})
