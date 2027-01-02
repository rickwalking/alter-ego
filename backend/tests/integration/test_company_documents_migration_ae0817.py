"""Alembic revision for the documents of a company.

Upgrade and downgrade run on a SQLite file at the previous head; the migration gate runs
the full chain on Postgres.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from rag_backend.infrastructure.database.models import CompanyDocumentModel
from tests.integration.test_autopilot_migration import _columns, _run_migration

_REVISION, _PARENT = "d7f1b3a9c5e2", "c5e8a2d7f940"
_TABLE = "company_documents"


def _stamp(path: Path, revision: str) -> None:
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE alembic_version SET version_num = ?", (revision,))


def test_up_and_down_and_again(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "documents.db"
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
        conn.execute("INSERT INTO alembic_version VALUES (?)", (_PARENT,))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    _run_migration("upgrade", _REVISION)
    assert _columns(path, _TABLE) == set(CompanyDocumentModel.__table__.columns.keys())
    _stamp(path, _PARENT)
    _run_migration("upgrade", _REVISION)
    _run_migration("downgrade", _PARENT)
    assert not _columns(path, _TABLE)
    _stamp(path, _REVISION)
    _run_migration("downgrade", _PARENT)
    assert not _columns(path, _TABLE)
