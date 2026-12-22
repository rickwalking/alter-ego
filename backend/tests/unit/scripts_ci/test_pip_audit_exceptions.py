"""The dependency audit still fails on any advisory outside the approved list."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
_APPROVED = {
    "PYSEC-2026-4403",
    "PYSEC-2026-4405",
    "PYSEC-2026-4406",
    "CVE-2026-137940",
}
_IGNORE = "--ignore-vuln="
_FAKE_UV = """#!/usr/bin/env python3
import json, os, sys
open(os.environ["ARGS_FILE"], "w").write(json.dumps(sys.argv[1:]))
ignored = {a.split("=", 1)[1] for a in sys.argv if a.startswith("--ignore-vuln=")}
sys.exit(1 if os.environ["ADVISORY"] not in ignored else 0)
"""


def _run_gate(tmp_path: Path, advisory: str) -> tuple[int, list[str]]:
    fake = tmp_path / "uv"
    fake.write_text(_FAKE_UV, encoding="utf-8")
    fake.chmod(0o755)
    args_file = tmp_path / "args.json"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "ARGS_FILE": str(args_file),
        "ADVISORY": advisory,
    }
    result = subprocess.run(
        ["bash", "scripts/ci/gates.sh", "backend:pip-audit"],
        cwd=REPO_ROOT,
        env=env,
        check=False,
        capture_output=True,
    )
    return result.returncode, json.loads(args_file.read_text(encoding="utf-8"))


@pytest.mark.parametrize("advisory", sorted(_APPROVED))
def test_an_approved_advisory_passes(tmp_path: Path, advisory: str) -> None:
    assert _run_gate(tmp_path, advisory)[0] == 0


def test_any_other_advisory_fails_the_gate(tmp_path: Path) -> None:
    code, args = _run_gate(tmp_path, "PYSEC-2099-1")
    assert code != 0
    assert {a.removeprefix(_IGNORE) for a in args if a.startswith(_IGNORE)} == _APPROVED
