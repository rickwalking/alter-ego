"""The personal carousel output is frozen; each seeded change below must be caught."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from rag_backend.agents.prompts import registry
from rag_backend.application.services.carousel_template import html_template, identity
from tests.support.identity_scan import PEDRO_IDENTITY, IdentityMarker, find_identity
from tests.support.personal_baseline import store
from tests.support.personal_baseline.inputs import MODES
from tests.support.personal_baseline.render import deck_html
from tests.support.personal_baseline.rules import file_checksums

pytestmark = pytest.mark.unit


async def _changed_files() -> set[str]:
    """Names of the baseline files the current code no longer reproduces."""
    committed, now = store.load(), await store.capture()
    assert committed.keys() == now.keys()
    return {
        name
        for name in committed
        if store.differences({name: committed[name]}, {name: now[name]})
    }


async def test_personal_output_matches_the_committed_baseline() -> None:
    changes = store.differences(store.load(), await store.capture())
    assert not changes, "\n".join([store.UPDATE_HINT, *changes[:80]])


async def test_capture_is_deterministic() -> None:
    assert await store.capture() == await store.capture()


async def test_one_changed_prompt_word_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    load_config = registry._load_prompt_config

    def _seeded(domain: str, name: str, version: str) -> dict[str, object]:
        config = dict(load_config(domain, name, version))
        if (domain, name) == ("carousel_pov", "content"):
            config["template"] = config["template"].replace("slide", "quadro", 1)
        return config

    monkeypatch.setattr(registry, "_load_prompt_config", _seeded)
    assert await _changed_files() == {"prompts/pov/content.txt"}


async def test_changed_cta_copy_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    original = identity.cta_copy
    monkeypatch.setattr(
        identity,
        "cta_copy",
        lambda cta, goal, language: original(cta, goal, language).replace("eu ", ""),
    )
    changed = await _changed_files()
    assert {f"html/{mode}.pt.html" for mode in MODES} <= changed
    assert "prompts/pov/content.txt" in changed


async def test_changed_slide_css_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    original = html_template.get_neon_shell_css
    monkeypatch.setattr(
        html_template,
        "get_neon_shell_css",
        lambda theme: original(theme).replace("font-size", "font-width", 1),
    )
    assert await _changed_files() == {f"html/{mode}.css" for mode in MODES}


def test_prompt_file_checksums_move_with_one_word(tmp_path: Path) -> None:
    copy = tmp_path / "prompts"
    shutil.copytree(registry.PROMPTS_DIR, copy)
    before = file_checksums(copy)
    edited = copy / "carousel_autofix" / "v1" / "en_retranslate.yaml"
    edited.write_text(edited.read_text(encoding="utf-8") + "word\n", encoding="utf-8")
    after = file_checksums(copy)
    assert {name for name in before if before[name] != after[name]} == {
        "carousel_autofix/v1/en_retranslate.yaml"
    }


@pytest.mark.parametrize(
    ("now", "changes"),
    [
        ('{"prompts": {"a": "1", "b": "2"}}', 0),
        ('{"prompts": {"a": "9"}}', 1),
        ('{"prompts": {"b": "2"}}', 1),
    ],
    ids=["new-source-allowed", "edited-source", "removed-source"],
)
def test_sources_may_grow_but_not_change(now: str, changes: int) -> None:
    committed = {"sources.json": '{"prompts": {"a": "1"}}'}
    assert len(store.differences(committed, {"sources.json": now})) == changes


def test_missing_and_uncommitted_files_are_differences() -> None:
    assert store.differences({"a": "x"}, {"b": "x"}) == [
        "a: missing",
        "b: not committed",
    ]


@pytest.mark.parametrize("mode", MODES)
def test_scanner_finds_the_owner_in_a_personal_deck(mode: str) -> None:
    kinds = {marker.kind for marker in find_identity(deck_html(mode, "pt"))}
    assert {"name", "site", "tagline", "avatar"} <= kinds


@pytest.mark.parametrize("marker", PEDRO_IDENTITY, ids=lambda marker: marker.text)
def test_scanner_finds_each_seeded_marker(marker: IdentityMarker) -> None:
    text = f"<p>Seguro de vida. {marker.text.upper()}</p>"
    assert marker in find_identity(text)


def test_scanner_reads_handles_and_ignores_a_clean_deck() -> None:
    assert find_identity("Siga @pedro-marins.ai")
    assert find_identity("<p>Pedro escolheu o beneficiário do seguro.</p>") == []
