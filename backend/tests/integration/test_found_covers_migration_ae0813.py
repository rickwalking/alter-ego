"""Alembic revision for the found covers (ADR-0043).

Upgrade and downgrade run on a SQLite file at the previous head; the migration gate runs
the full chain on Postgres.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from tests.integration.test_autopilot_migration import (
    _alembic_config,
    _columns,
    _run_migration,
)

_REVISION, _PARENT = "a3d5c7e9f1b2", "b4e0a2d7f385"
_TABLE = "autopilot_found_covers"


def test_the_revision_follows_the_last_one() -> None:
    _command, cfg, script_cls = _alembic_config()
    script = script_cls.from_config(cfg)
    revision = script.get_revision(_REVISION)
    assert revision is not None
    assert revision.down_revision == _PARENT
    assert len(script.get_heads()) == 1


def _stamped(tmp_path: Path) -> Path:
    path = tmp_path / "found.db"
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
        conn.execute("INSERT INTO alembic_version VALUES (?)", (_PARENT,))
        conn.execute("CREATE TABLE topic_candidates (id CHAR(32) PRIMARY KEY)")
    return path


def _stamp(path: Path, revision: str) -> None:
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE alembic_version SET version_num = ?", (revision,))


def test_up_and_down_and_again(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = _stamped(tmp_path)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    _run_migration("upgrade", _REVISION)
    assert {"topic_candidate_id", "keywords", "photo"} <= _columns(path, _TABLE)
    _stamp(path, _PARENT)
    _run_migration("upgrade", _REVISION)
    _run_migration("downgrade", _PARENT)
    assert not _columns(path, _TABLE)
    _stamp(path, _REVISION)
    _run_migration("downgrade", _PARENT)
    assert not _columns(path, _TABLE)
