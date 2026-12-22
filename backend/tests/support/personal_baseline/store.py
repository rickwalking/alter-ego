"""Capture, write and compare the committed personal baseline."""

from __future__ import annotations

import difflib
import json
from pathlib import Path

from tests.support.personal_baseline.prompts import all_prompts
from tests.support.personal_baseline.render import all_html
from tests.support.personal_baseline.rules import SOURCES_FILE, all_rules

BASELINE_DIR = Path(__file__).parents[2] / "snapshots" / "personal"
UPDATE_HINT = (
    "The personal carousel output changed. If Pedro asked for it, run "
    "`uv run python -m tests.support.personal_baseline` and review the diff."
)


async def capture() -> dict[str, str]:
    """Render the whole baseline now: file name to text."""
    return {**await all_prompts(), **all_html(), **all_rules()}


def write(files: dict[str, str]) -> None:
    """Replace the committed baseline with ``files``."""
    for old in BASELINE_DIR.rglob("*"):
        if old.is_file():
            old.unlink()
    for name, text in files.items():
        path = BASELINE_DIR / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def load() -> dict[str, str]:
    """The committed baseline: file name to text."""
    return {
        path.relative_to(BASELINE_DIR).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(BASELINE_DIR.rglob("*"))
        if path.is_file()
    }


def _source_changes(expected: str, actual: str) -> list[str]:
    """Frozen sources that changed or vanished; new sources are allowed.

    A new prompt version or a new profile's prompts add entries without touching
    the personal ones, so only the committed entries are compared.
    """
    now = json.loads(actual)
    return [
        f"{SOURCES_FILE}: {group}/{name} changed or was removed"
        for group, entries in json.loads(expected).items()
        for name, value in entries.items()
        if now[group].get(name) != value
    ]


def _text_changes(name: str, expected: str, actual: str) -> list[str]:
    return list(
        difflib.unified_diff(
            expected.splitlines(),
            actual.splitlines(),
            f"committed/{name}",
            f"now/{name}",
            lineterm="",
            n=1,
        )
    )


def differences(expected: dict[str, str], actual: dict[str, str]) -> list[str]:
    """Readable differences between two baselines; empty when they match."""
    changes = [f"{name}: missing" for name in sorted(set(expected) - set(actual))]
    changes += [
        f"{name}: not committed" for name in sorted(set(actual) - set(expected))
    ]
    for name in sorted(set(expected) & set(actual)):
        if expected[name] == actual[name]:
            continue
        if name == SOURCES_FILE:
            changes += _source_changes(expected[name], actual[name])
        else:
            changes += _text_changes(name, expected[name], actual[name])
    return changes


__all__ = ["BASELINE_DIR", "UPDATE_HINT", "capture", "differences", "load", "write"]
