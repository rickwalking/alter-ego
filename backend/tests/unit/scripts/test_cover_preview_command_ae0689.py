"""The documented preview command as a real standalone process.

Feature: Varied automatic covers
(tests/features/autopilot_varied_covers_ae0689.feature). Importing the editorial
module on its own hits the autopilot/editorial import cycle, which a test that
imports the module in an already loaded process cannot see.
"""

from __future__ import annotations

import os
import subprocess  # noqa: S404  # integrity-ok: a standalone-process test must spawn the real module
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[3]
MODULE = "rag_backend.scripts.cover_preview"
SETTINGS = ("SECRET_KEY", "ANON_SECRET_KEY", "DATABASE_URL")


def test_the_documented_command_starts() -> None:
    """Scenario: The documented command starts on its own."""
    env = {key: value for key, value in os.environ.items() if key not in SETTINGS}
    env["PYTHONPATH"] = str(BACKEND / "src")

    result = subprocess.run(  # noqa: S603  # integrity-ok: fixed interpreter and module
        [sys.executable, "-m", MODULE, "--help"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "--generate" in result.stdout
    assert f"python -m {MODULE}" in result.stdout
