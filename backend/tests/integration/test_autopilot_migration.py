"""Alembic revisions for the autopilot tables.

Proves the latest revision is the single head and that upgrade/downgrade apply
on a database stamped at the pre-autopilot head. The full chain from base is
PostgreSQL (an older revision uses ``ALTER COLUMN … TYPE``, which SQLite
rejects); CI's migration gate runs that chain.

Revision chain: the insights revision (per-post Instagram insights snapshots) sits on
top of the POV thesis one, then the image bridge, the audience-hours cache and the
pov_news quotes revisions; the site publish schedules revision is the head.

``ALEMBIC_HEAD`` is the current single alembic head: a new migration bumps only that
constant, while the per-revision tests keep asserting their own parent chain.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

_PREVIOUS_HEAD = "c9d0e1f2a3b4"
_PARENT_HEAD = "b1c2d3e4f5a6"
_THIS_HEAD = "c2d3e4f5a6b7"
_SINGLE_HEAD = "d3e4f5a6b7c8"
_AUDIENCE_HEAD = "a0e4f0a4b4c4"
_QUOTES_HEAD = "c4d5e6f7a8b9"
_COVER_HEAD = "d5e6f7a8b9c0"
_GENERATION_RUNS_HEAD = "d1b0cf9cd80d"
_IG_MEDIA_REVISION = "f9a0b1c2d3e4"
_IG_MEDIA_PARENT = "e7a91c4d2f60"
_BOOSTS_REVISION = "a8b9c0d1e2f3"
_FLAG_REVISION = "b9c0d1e2f3a4"
_TOKEN_VERSION_REVISION = "c0d1e2f3a4b5"
ALEMBIC_HEAD = "f1d5b7c3e9a2"
_COMPANY_CHANNELS_REVISION = "e9c4a6b2d8f1"
_COMPANY_DOCUMENTS_REVISION = "d7f1b3a9c5e2"
_COMPANY_RUBRICS_REVISION = "c5e8a2d7f940"
_FOUND_COVERS_REVISION = "a3d5c7e9f1b2"
_VISUAL_TEMPLATE_REVISION = "b4e0a2d7f385"
_STUDIO_COMPANIES_REVISION = "b6f2d8a1c394"
_AUTHOR_IDENTITY_REVISION = "a3d9f1c6e274"
_PICTURE_REQUESTS_REVISION = "f7e2a4c9b1d8"
_SITE_REMOVALS_REVISION = "b6c7d8e9f0a2"
_PICTURE_STARTS_REVISION = "a5b6c7d8e9f1"
_DASHBOARD_AUTOPILOT_REVISION = "f4a5b6c8d9e0"
_SLIDE_DRAFTS_REVISION = "e3f4a5b6c8d9"
_STUDIO_AGENTS_REVISION = "d2e3f4a5b6c8"
_SAVED_COVERS_REVISION = "c0d1e2f3a4b6"
_DAILY_CAROUSELS_REVISION = "d1e2f3a4b5c7"
_COMPANIES_REVISION = "b9c0d1e2f3a5"
_SCENES_REVISION = "a8b9c0d1e2f4"
_PROFILE_REVISION = "f6a7b8c9d0e2"
_SCHEDULES_REVISION = "e5f6a7b8c9d1"
_SOURCES_REVISION = "d4e5f6a7b8c0"
_REPOSTS_REVISION = "c3d4e5f6a7b9"
_BASELINES_REVISION = "b2c3d4e5f6a8"
_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_TABLES = (
    "autopilot_runs",
    "topic_candidates",
    "integration_credentials",
    "telegram_updates",
    "autopilot_served_urls",
    "autopilot_x_signals",
    "instagram_manual_publishes",
    "autopilot_notify_cursor",
    "instagram_post_insights",
    "instagram_stories",
)


def _alembic_config():
    """Import the alembic library, not the local ``backend/alembic`` folder."""
    saved = list(sys.path)
    sys.path = [entry for entry in sys.path if Path(entry).resolve() != _BACKEND_ROOT]
    sys.modules.pop("alembic", None)
    try:
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        from alembic import command
    finally:
        sys.path = saved
    cfg = Config(str(_BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(_BACKEND_ROOT / "alembic"))
    return command, cfg, ScriptDirectory


def _run_migration(direction: str, revision: str) -> None:
    command, cfg, _script = _alembic_config()
    {"upgrade": command.upgrade, "downgrade": command.downgrade}[direction](
        cfg, revision
    )


def _tables(db_path: Path) -> set[str]:
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    finally:
        conn.close()
    return {row[0] for row in rows}


def _columns(db_path: Path, table: str) -> set[str]:
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    finally:
        conn.close()
    return {row[1] for row in rows}


def test_autopilot_revision_is_the_only_head() -> None:
    """``alembic heads`` is a single head that descends from the autopilot one."""
    _command, cfg, script_cls = _alembic_config()
    script = script_cls.from_config(cfg)
    assert list(script.get_heads()) == [ALEMBIC_HEAD]
    insurer_approvals = script.get_revision(ALEMBIC_HEAD)
    assert insurer_approvals is not None
    assert insurer_approvals.down_revision == _COMPANY_CHANNELS_REVISION
    company_channels = script.get_revision(_COMPANY_CHANNELS_REVISION)
    assert company_channels is not None
    assert company_channels.down_revision == _COMPANY_DOCUMENTS_REVISION
    company_documents = script.get_revision(_COMPANY_DOCUMENTS_REVISION)
    assert company_documents is not None
    assert company_documents.down_revision == _COMPANY_RUBRICS_REVISION
    company_rubrics = script.get_revision(_COMPANY_RUBRICS_REVISION)
    assert company_rubrics is not None
    assert company_rubrics.down_revision == _FOUND_COVERS_REVISION
    found_covers = script.get_revision(_FOUND_COVERS_REVISION)
    assert found_covers is not None
    assert found_covers.down_revision == _VISUAL_TEMPLATE_REVISION
    visual_template = script.get_revision(_VISUAL_TEMPLATE_REVISION)
    assert visual_template is not None
    assert visual_template.down_revision == _STUDIO_COMPANIES_REVISION
    studio_companies = script.get_revision(_STUDIO_COMPANIES_REVISION)
    assert studio_companies is not None
    assert studio_companies.down_revision == _AUTHOR_IDENTITY_REVISION
    author_identity = script.get_revision(_AUTHOR_IDENTITY_REVISION)
    assert author_identity is not None
    assert author_identity.down_revision == _PICTURE_REQUESTS_REVISION
    picture_requests = script.get_revision(_PICTURE_REQUESTS_REVISION)
    assert picture_requests is not None
    assert picture_requests.down_revision == _SITE_REMOVALS_REVISION
    site_removals = script.get_revision(_SITE_REMOVALS_REVISION)
    assert site_removals is not None
    assert site_removals.down_revision == _PICTURE_STARTS_REVISION
    picture_starts = script.get_revision(_PICTURE_STARTS_REVISION)
    assert picture_starts is not None
    assert picture_starts.down_revision == _DASHBOARD_AUTOPILOT_REVISION
    dashboard_autopilot = script.get_revision(_DASHBOARD_AUTOPILOT_REVISION)
    assert dashboard_autopilot is not None
    assert dashboard_autopilot.down_revision == _SLIDE_DRAFTS_REVISION
    slide_drafts = script.get_revision(_SLIDE_DRAFTS_REVISION)
    assert slide_drafts is not None
    assert slide_drafts.down_revision == _STUDIO_AGENTS_REVISION
    studio_agents = script.get_revision(_STUDIO_AGENTS_REVISION)
    assert studio_agents is not None
    assert studio_agents.down_revision == _SAVED_COVERS_REVISION
    saved_covers = script.get_revision(_SAVED_COVERS_REVISION)
    assert saved_covers is not None
    assert saved_covers.down_revision == _DAILY_CAROUSELS_REVISION
    daily_carousels = script.get_revision(_DAILY_CAROUSELS_REVISION)
    assert daily_carousels is not None
    assert daily_carousels.down_revision == _COMPANIES_REVISION
    companies = script.get_revision(_COMPANIES_REVISION)
    assert companies is not None
    assert companies.down_revision == _SCENES_REVISION
    scenes = script.get_revision(_SCENES_REVISION)
    assert scenes is not None
    assert scenes.down_revision == _PROFILE_REVISION
    profile = script.get_revision(_PROFILE_REVISION)
    assert profile is not None
    assert profile.down_revision == _SCHEDULES_REVISION
    schedules = script.get_revision(_SCHEDULES_REVISION)
    assert schedules is not None
    assert schedules.down_revision == _SOURCES_REVISION
    sources = script.get_revision(_SOURCES_REVISION)
    assert sources is not None
    assert sources.down_revision == _REPOSTS_REVISION
    reposts = script.get_revision(_REPOSTS_REVISION)
    assert reposts is not None
    assert reposts.down_revision == _BASELINES_REVISION
    baselines = script.get_revision(_BASELINES_REVISION)
    assert baselines is not None
    assert baselines.down_revision == _TOKEN_VERSION_REVISION
    token_version = script.get_revision(_TOKEN_VERSION_REVISION)
    assert token_version is not None
    assert token_version.down_revision == _FLAG_REVISION
    flag = script.get_revision(_FLAG_REVISION)
    assert flag is not None
    assert flag.down_revision == _BOOSTS_REVISION
    boosts = script.get_revision(_BOOSTS_REVISION)
    assert boosts is not None
    assert boosts.down_revision == _IG_MEDIA_REVISION
    media = script.get_revision(_IG_MEDIA_REVISION)
    assert media is not None
    assert media.down_revision == _IG_MEDIA_PARENT
    events = script.get_revision(_IG_MEDIA_PARENT)
    assert events is not None
    assert events.down_revision == _GENERATION_RUNS_HEAD
    runs = script.get_revision(_GENERATION_RUNS_HEAD)
    assert runs is not None
    assert runs.down_revision == "344dec4495d3"
    cover = script.get_revision(_COVER_HEAD)
    assert cover is not None
    assert cover.down_revision == _QUOTES_HEAD
    quotes = script.get_revision(_QUOTES_HEAD)
    assert quotes is not None
    assert quotes.down_revision == _AUDIENCE_HEAD
    audience = script.get_revision(_AUDIENCE_HEAD)
    assert audience is not None
    assert audience.down_revision == _SINGLE_HEAD
    bridge = script.get_revision(_SINGLE_HEAD)
    assert bridge is not None
    assert bridge.down_revision == _THIS_HEAD
    revision = script.get_revision(_THIS_HEAD)
    assert revision is not None
    assert revision.down_revision == _PARENT_HEAD


def test_upgrade_and_downgrade_on_a_stamped_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Upgrade from the pre-autopilot head creates the tables; downgrade drops them."""
    db_path = tmp_path / "autopilot.db"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE carousel_projects (id VARCHAR(36) PRIMARY KEY)")
    conn.execute("CREATE TABLE carousel_creator_assets (id VARCHAR(36) PRIMARY KEY)")
    conn.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
    conn.execute(
        "INSERT INTO alembic_version (version_num) VALUES (?)",
        (_PREVIOUS_HEAD,),
    )
    conn.commit()
    conn.close()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    _run_migration("upgrade", "head")

    present = _tables(db_path)
    for name in _TABLES:
        assert name in present
    assert "carousel_generation_events" in present
    assert "ig_media" in present
    assert "boost_requests" in present
    assert "boost_request_events" in present
    assert {
        "likes",
        "comments",
        "avg_watch_time_ms",
        "total_watch_time_ms",
    } <= _columns(db_path, "instagram_post_insights")
    topic_columns = _columns(db_path, "topic_candidates")
    assert "why_viral" in topic_columns
    assert {"image_style", "image_guidance"} <= topic_columns
    assert "signal_hash" in topic_columns
    assert {"content_mode", "thesis_draft"} <= topic_columns
    assert "pov_thesis" in _columns(db_path, "autopilot_runs")
    run_columns = _columns(db_path, "autopilot_runs")
    assert "carousel_project_id" in run_columns
    assert "ig_post_id" in run_columns
    assert "ig_container_created_at" in run_columns
    assert "state" in _columns(db_path, "autopilot_runs")
    for column in (
        "start_attempts",
        "rework_phase",
        "rework_feedback",
        "escalated_version",
        "scheduled_at",
    ):
        assert column in run_columns
    manual_columns = _columns(db_path, "instagram_manual_publishes")
    assert {
        "carousel_project_id",
        "state",
        "ig_post_id",
        "claimed_at",
    } <= manual_columns
    assert {
        "carousel_project_id",
        "state",
        "story_container_id",
        "story_container_created_at",
        "story_media_id",
        "error",
    } <= _columns(db_path, "instagram_stories")
    signal_columns = _columns(db_path, "autopilot_x_signals")
    assert "source" in signal_columns
    assert "text" in signal_columns
    assert "posted_at" in signal_columns
    index_conn = sqlite3.connect(db_path)
    try:
        indexes = index_conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'autopilot_runs'"
        ).fetchall()
    finally:
        index_conn.close()
    index_names = {row[0] for row in indexes}
    assert "idx_autopilot_runs_state_updated_at" in index_names
    assert "idx_autopilot_runs_state_scheduled_at" in index_names

    _run_migration("downgrade", _PREVIOUS_HEAD)

    remaining = _tables(db_path)
    for name in _TABLES:
        assert name not in remaining
    assert "carousel_generation_events" not in remaining
    assert "ig_media" not in remaining
    assert "boost_requests" not in remaining
    assert "carousel_projects" in remaining
