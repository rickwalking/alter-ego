"""Load and check the prompt pack manifests in ``packs/``.

A manifest maps a capability and a content mode to one versioned prompt file.
``packs/business/v1.yaml`` is the pack named ``business/v1``.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from rag_backend.agents.prompts.pack_errors import PromptPackError
from rag_backend.agents.prompts.registry import PROMPTS_DIR
from rag_backend.domain.constants.prompt_packs import ANY_MODE, PromptCapability
from rag_backend.domain.models.prompt_scope import PromptScope

PACKS_DIR = PROMPTS_DIR / "packs"
_SUFFIX = ".yaml"
_ERR_UNKNOWN_PACK = "no prompt pack named {!r}"
_ERR_INVALID = "prompt pack {!r} is not valid: {}"
_ERR_REPEATED = "prompt pack {!r} maps {}/{} twice"
_ERR_NO_FILE = "prompt pack {!r} points to a missing file: {}"
_ERR_NO_PROMPT = "prompt pack {!r} has no {} prompt for {!r}"


class PackPrompt(BaseModel):
    """One prompt file and what it is used for."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    capability: PromptCapability
    mode: str
    domain: str
    name: str
    version: str

    @property
    def path(self) -> str:
        """The file, relative to the prompts folder."""
        return f"{self.domain}/{self.version}/{self.name}{_SUFFIX}"


class PackManifest(BaseModel):
    """A pack file as written."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    strict: bool
    prompts: tuple[PackPrompt, ...] = Field(min_length=1)


@dataclass(frozen=True)
class PromptPack:
    """A checked pack; ``digest`` covers the manifest and every file it names."""

    name: str
    strict: bool
    digest: str
    prompts: tuple[PackPrompt, ...] = field(repr=False)

    def find(self, capability: PromptCapability, mode: str) -> PackPrompt:
        """The prompt of a mode, else the one shared by every mode."""
        by_mode = {p.mode: p for p in self.prompts if p.capability is capability}
        prompt = by_mode.get(mode) or by_mode.get(ANY_MODE)
        if prompt is None:
            raise PromptPackError(_ERR_NO_PROMPT.format(self.name, capability, mode))
        return prompt


def _manifest(name: str, text: str) -> PackManifest:
    try:
        manifest = PackManifest.model_validate(yaml.safe_load(text))
    except (yaml.YAMLError, ValidationError) as exc:
        raise PromptPackError(_ERR_INVALID.format(name, exc)) from exc
    seen: set[tuple[PromptCapability, str]] = set()
    for prompt in manifest.prompts:
        key = (prompt.capability, prompt.mode)
        if key in seen:
            raise PromptPackError(_ERR_REPEATED.format(name, *key))
        seen.add(key)
    return manifest


@lru_cache(maxsize=16)
def load_pack(name: str) -> PromptPack:
    """The pack called ``name``; raises ``PromptPackError`` when it is unusable."""
    if name not in pack_names():
        raise PromptPackError(_ERR_UNKNOWN_PACK.format(name))
    text = (PACKS_DIR / f"{name}{_SUFFIX}").read_text(encoding="utf-8")
    manifest = _manifest(name, text)
    digest = hashlib.sha256(text.encode())
    for prompt in manifest.prompts:
        path = PROMPTS_DIR / prompt.path
        if not path.is_file():
            raise PromptPackError(_ERR_NO_FILE.format(name, prompt.path))
        digest.update(path.read_bytes())
    return PromptPack(name, manifest.strict, digest.hexdigest(), manifest.prompts)


def pack_names() -> tuple[str, ...]:
    """Every pack this release ships."""
    files = sorted(PACKS_DIR.rglob(f"*{_SUFFIX}"))
    return tuple(_name(path) for path in files)


def _name(path: Path) -> str:
    return path.relative_to(PACKS_DIR).with_suffix("").as_posix()


def scope_prompt(scope: PromptScope, capability: PromptCapability) -> PackPrompt:
    """The prompt file a carousel's scope uses for ``capability``."""
    return load_pack(scope.prompt_files).find(capability, scope.mode)


__all__ = [
    "PACKS_DIR",
    "PackPrompt",
    "PromptPack",
    "load_pack",
    "pack_names",
    "scope_prompt",
]
