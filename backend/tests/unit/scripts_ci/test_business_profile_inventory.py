"""The business profile inventory names every module that calls a prompt.

Here because it reads ``docs/``, which the mutation job's copy does not have.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from rag_backend.agents.prompts import registry

pytestmark = pytest.mark.unit

_REPO_ROOT = Path(__file__).resolve().parents[4]
_INVENTORY = _REPO_ROOT / "docs" / "plans" / "business-profile-inventory.md"
_PACKAGE = Path(registry.__file__).parents[2]
_PROMPT_CALLS = {"render_prompt", "render_scoped_prompt", "get_system_prompt"}


def _calls_a_prompt(path: Path) -> bool:
    return any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in _PROMPT_CALLS
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
    )


def test_inventory_lists_every_prompt_caller() -> None:
    text = _INVENTORY.read_text(encoding="utf-8")
    callers = {
        path.relative_to(_PACKAGE).as_posix()
        for path in _PACKAGE.rglob("*.py")
        if path != Path(registry.__file__) and _calls_a_prompt(path)
    }
    assert len(callers) > 10
    assert {caller for caller in callers if f"`{caller}`" not in text} == set()
    assert "unknown" not in text.lower()
