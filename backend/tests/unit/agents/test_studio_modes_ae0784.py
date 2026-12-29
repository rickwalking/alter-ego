"""Which prompts and slides each content mode gets.

Gherkin: tests/features/studio_modes_ae0784.feature
"""

from __future__ import annotations

import re

import pytest

from rag_backend.agents.prompts.registry import render_scoped_prompt
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.presentation_policy_range import (
    expand_policy_for_count,
)
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.models.prompt_scope import PackVoice, PromptScope

_VOICE = PackVoice(profile_name="Mercado Aurora", forbidden_phrases=("imperdível",))
_ROLES = {
    "educational": (
        *("hook", "overview", "rule", "rule", "rule", "twist", "save", "cta"),
    ),
    "news_analysis": (
        *("hook", "news", "impact", "impact", "impact", "twist", "verdict", "cta"),
    ),
}


def _outline(pack: str, mode: str) -> str:
    values: dict[str, object] = {
        "topic": "Troca de produto",
        "audience": "Clientes",
        "brief": "Prazo de troca",
        "sources": "[S1] Prazo de 30 dias.",
        "roles": _ROLES[mode],
        "slide_count": 8,
        "locale": "pt",
        "phase": "outline",
        "presentation_policy_context": "limites",
    }
    scope = PromptScope(pack=pack, mode=mode, voice=_VOICE)
    return render_scoped_prompt(scope, PromptCapability.OUTLINE, values).text


def _content(pack: str, mode: str, role: str) -> str:
    values: dict[str, object] = {
        "slide_number": 3,
        "title": "O prazo depende do produto",
        "key_points": "Nota fiscal na mão",
        "role": role,
        "hook_text": "A nota sumiu. E agora?",
        "locale": "pt",
        "phase": "content",
        "presentation_policy_context": "limites",
        "persona_context": "Frases curtas.",
        "quality_rubric": "rubrica",
        "slide_limits": "heading: 64",
    }
    scope = PromptScope(pack=pack, mode=mode, voice=_VOICE)
    return render_scoped_prompt(scope, PromptCapability.CONTENT, values).text


def _words(text: str) -> str:
    return re.sub(r"\s+", " ", text)


# Scenario: The modes a studio already had keep their texts
@pytest.mark.parametrize("mode", sorted(_ROLES))
def test_the_new_company_pack_keeps_the_texts_it_had(mode: str) -> None:
    old, new = "business/v4", "business/v5"
    assert _words(_outline(new, mode)) == _words(_outline(old, mode))
    for role in _ROLES[mode]:
        assert _words(_content(new, mode, role)) == _words(_content(old, mode, role))


# Scenario: Existing carousels do not change
@pytest.mark.parametrize("mode", ["news_analysis", "pov", "pov_news"])
def test_an_older_mode_keeps_its_pack(mode: str) -> None:
    assert PromptScope(mode=mode).mode_pack == "legacy"


# Scenario: The added modes write with their own prompts
@pytest.mark.parametrize("mode", ["educational", "story", "curiosities"])
def test_an_added_mode_has_its_own_pack(mode: str) -> None:
    assert PromptScope(mode=mode).mode_pack == "personal/v1"
    assert PromptScope(pack="business/v5", mode=mode).mode_pack == "business/v5"


# Scenario: The chosen mode decides the slides
@pytest.mark.parametrize("count", [7, 8])
@pytest.mark.parametrize(
    ("version", "before", "repeated", "after"),
    [
        ("story_v1", ("hook", "scene"), "event", ("turn", "meaning", "cta")),
        ("curiosities_v1", ("hook",), "fact", ("recap", "cta")),
    ],
)
def test_the_mode_decides_the_slides(
    version: str,
    before: tuple[str, ...],
    repeated: str,
    after: tuple[str, ...],
    count: int,
) -> None:
    policy = expand_policy_for_count(load_presentation_policy(version), count)
    middle = (repeated,) * (count - len(before) - len(after))
    assert tuple(slide.role for slide in policy.slides) == (*before, *middle, *after)
