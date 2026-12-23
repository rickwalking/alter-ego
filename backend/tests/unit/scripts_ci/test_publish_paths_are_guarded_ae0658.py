"""Every function that sends something out or makes it public checks the profile.

Gherkin: tests/features/profile_publication_guard_ae0658.feature

A function that writes to another service, or marks a row public, must call a
publication check itself or be listed below with the reason it does not publish.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from rag_backend.modules import business_profile

pytestmark = pytest.mark.unit

_PACKAGE = Path(business_profile.__file__).parents[2]
_GUARDS = frozenset({
    "ensure_profile_can_publish",
    "ensure_post_can_publish",
    "ensure_graph_write_allowed",
    "_publishable",
})
_WRITES = frozenset({"post", "put", "patch", "delete", "request", "send"})
_OWNER_CHAT = "a message to the owner's own Telegram chat"
_ALERT = "an alert to the operator"
_MODEL_CALL = "a request to an AI model"
_REPOST_CHAT = "modules/autopilot/infrastructure/repost_notifier.py"
_SIDECAR = "infrastructure/external/opencode_sidecar_model.py"
_NOT_PUBLISHING = {
    "infrastructure/notifications/llm_alerts.py::_post": _ALERT,
    f"{_SIDECAR}::_delete_quietly": _MODEL_CALL,
    f"{_SIDECAR}::_post_json": _MODEL_CALL,
    "modules/image_bridge/infrastructure/webhook_client.py::deliver": _MODEL_CALL,
    "modules/autopilot/api/reels.py::stream_video": "a read of the owner's video",
    "modules/autopilot/infrastructure/boost_notifier.py::send": _OWNER_CHAT,
    f"{_REPOST_CHAT}::_photo": _OWNER_CHAT,
    f"{_REPOST_CHAT}::_prompt": _OWNER_CHAT,
    f"{_REPOST_CHAT}::_video": _OWNER_CHAT,
    f"{_REPOST_CHAT}::edit": _OWNER_CHAT,
    f"{_REPOST_CHAT}::tell": _OWNER_CHAT,
    "modules/autopilot/infrastructure/telegram_notifier.py::_request": _OWNER_CHAT,
    "modules/autopilot/infrastructure/telegram_reply.py::_post": _OWNER_CHAT,
    "modules/autopilot/scripts/set_webhook.py::_post": "the bot's own setup",
    "modules/publishing/infrastructure/legacy_publishing_acl.py::_release_row": (
        "its only caller, release_public, checks first"
    ),
}


def _is_http_client(node: ast.expr) -> bool:
    name = node.attr if isinstance(node, ast.Attribute) else getattr(node, "id", "")
    return "client" in name.lower() or name == "httpx"


def _makes_public(node: ast.AST) -> bool:
    if isinstance(node, ast.keyword):
        return node.arg == "is_public" and _is_true(node.value)
    if not isinstance(node, ast.Assign):
        return False
    names = {t.attr for t in node.targets if isinstance(t, ast.Attribute)}
    if "is_public" in names:
        return _is_true(node.value)
    return "status" in names and "BlogPostStatus.PUBLISHED" in ast.unparse(node.value)


def _is_true(node: ast.expr) -> bool:
    return isinstance(node, ast.Constant) and node.value is True


def _sends(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in _WRITES
        and _is_http_client(node.func.value)
    )


def _called(function: ast.AST) -> set[str]:
    return {
        node.func.id
        for node in ast.walk(function)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }


def unguarded(source: str) -> set[str]:
    """Functions of ``source`` that publish or send without a check."""
    return {
        function.name
        for function in ast.walk(ast.parse(source))
        if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
        and any(_sends(node) or _makes_public(node) for node in ast.walk(function))
        and not _called(function) & _GUARDS
    }


def _found() -> set[str]:
    return {
        f"{path.relative_to(_PACKAGE).as_posix()}::{name}"
        for path in _PACKAGE.rglob("*.py")
        for name in unguarded(path.read_text(encoding="utf-8"))
    }


# Scenario: A new publish path needs the check
def test_every_publish_path_is_guarded_or_listed() -> None:
    assert _found() == set(_NOT_PUBLISHING)


# Scenario: A new publish path needs the check
@pytest.mark.parametrize(
    "body",
    [
        "await self._client.post(url, data=form)",
        "await client.request('POST', url)",
        "httpx.post(url)",
        "project.is_public = True",
        "stmt.values(is_public=True)",
        "post.status = BlogPostStatus.PUBLISHED.value",
    ],
)
def test_a_path_without_the_check_is_caught(body: str) -> None:
    seeded = f"async def share(self):\n    {body}\n"
    assert unguarded(seeded) == {"share"}
    guarded = f"async def share(self):\n    ensure_profile_can_publish()\n    {body}\n"
    assert unguarded(guarded) == set()
