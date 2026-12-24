"""Third-party actions are pinned, and no real password is in the repository.

Gherkin: tests/features/security_hardening_ae0693.feature
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_WORKFLOWS = sorted((_ROOT / ".github" / "workflows").glob("*.yml"))
_USES = re.compile(r"^\s*(?:- )?uses:\s*([^\s#]+)", re.MULTILINE)
_COMMIT = re.compile(r"@[0-9a-f]{40}$")
_OWN = ("actions/", "./")
_DATABASE_PASSWORD = re.compile(r"postgres(?:ql)?(?:\+\w+)?://\w+:([A-Za-z0-9+/=_-]+)@")
_LONGEST_PLACEHOLDER = 20
_SOURCES = ("backend/scripts", "backend/src", "backend/tests", "scripts", "ops", "docs")
_TEXT_FILES = {".py", ".sh", ".md", ".yml", ".yaml", ".toml"}


def _unpinned(workflow: str) -> list[str]:
    """Actions that are neither GitHub's own nor fixed to a commit."""
    return [
        used
        for used in _USES.findall(workflow)
        if not used.startswith(_OWN) and not _COMMIT.search(used)
    ]


def _real_passwords(text: str) -> list[str]:
    """Passwords in a database address that are too long to be a placeholder."""
    found = _DATABASE_PASSWORD.findall(text)
    return [one for one in found if len(one) > _LONGEST_PLACEHOLDER]


# Scenario: A third party's action cannot change under the deploy
@pytest.mark.unit
def test_every_third_party_action_names_a_commit() -> None:
    assert _WORKFLOWS
    assert {f.name: _unpinned(f.read_text()) for f in _WORKFLOWS} == {
        f.name: [] for f in _WORKFLOWS
    }


@pytest.mark.unit
@pytest.mark.parametrize("version", ["master", "v1", "v1.2.5", "c4f7028"])
def test_a_moving_version_is_found(version: str) -> None:
    step = (
        f"      - uses: actions/checkout@v4\n        uses: someone/deploy@{version}\n"
    )
    assert _unpinned(step) == [f"someone/deploy@{version}"]


# Scenario: No password in a database address
@pytest.mark.unit
def test_no_database_password_is_committed() -> None:
    files = [
        path
        for folder in _SOURCES
        for path in (_ROOT / folder).rglob("*")
        if path.suffix in _TEXT_FILES and path.is_file()
    ]
    leaks = [
        str(path.relative_to(_ROOT))
        for path in files
        if _real_passwords(path.read_text(errors="ignore"))
    ]
    assert files
    assert leaks == []


@pytest.mark.unit
def test_a_generated_password_is_found() -> None:
    generated = "x9" * 22
    assert _real_passwords(f"postgresql://u:{generated}@db:5432/d") == [generated]
