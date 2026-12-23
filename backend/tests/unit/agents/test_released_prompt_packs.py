"""A released prompt pack never changes: carousels are frozen on its text."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

from rag_backend.agents.prompts import pack_manifest

_RELEASED = {
    "business/v1": "44155274a6881303c767e0273f71f5ce6f395afd135c33e3b70efc0b27535a43",
    "business/v2": "125554c5a74a610029196ab44000974bf9196fa198c48cdb8f7affe599593100",
    "business/v3": "2e17b214d1d179bda79486b32779fde9a89a570360c6e8f1232d13a274726b7c",
    "legacy": "ce9d8dfcca94433ab90e9473ea49b7f40e481395e03b70361fd8d19b24c3a38d",
}
_HINT = (
    "These prompt packs differ from their recorded digest. A released pack must not "
    "change: put the new text in a new version folder and pack, and record it here."
)


def _changed() -> set[str]:
    """Packs that were edited, removed, or shipped without a recorded digest."""
    shipped = {
        name: pack_manifest.load_pack(name).digest
        for name in pack_manifest.pack_names()
    }
    return {name for name, _ in shipped.items() ^ _RELEASED.items()}


@pytest.fixture
def copied_prompts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """A copy of the real prompts that a test may edit."""
    copied = tmp_path / "prompts"
    shutil.copytree(pack_manifest.PROMPTS_DIR, copied)
    monkeypatch.setattr(pack_manifest, "PROMPTS_DIR", copied)
    monkeypatch.setattr(pack_manifest, "PACKS_DIR", copied / "packs")
    pack_manifest.load_pack.cache_clear()
    yield copied
    pack_manifest.load_pack.cache_clear()


def test_released_packs_are_unchanged() -> None:
    assert _changed() == set(), _HINT


@pytest.mark.usefixtures("copied_prompts")
def test_an_untouched_copy_is_unchanged() -> None:
    assert _changed() == set()


def test_an_edited_prompt_file_is_caught(copied_prompts: Path) -> None:
    prompt = copied_prompts / "business/v1/translation.yaml"
    prompt.write_text(prompt.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert _changed() == {"business/v1", "business/v2", "business/v3"}


def test_an_edited_manifest_is_caught(copied_prompts: Path) -> None:
    manifest = copied_prompts / "packs/business/v1.yaml"
    manifest.write_text(manifest.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert _changed() == {"business/v1"}


def test_a_removed_pack_is_caught(copied_prompts: Path) -> None:
    (copied_prompts / "packs/business/v1.yaml").unlink()
    assert _changed() == {"business/v1"}


def test_a_pack_without_a_recorded_digest_is_caught(copied_prompts: Path) -> None:
    packs = copied_prompts / "packs/business"
    shutil.copy(packs / "v1.yaml", packs / "v9.yaml")
    assert _changed() == {"business/v9"}
