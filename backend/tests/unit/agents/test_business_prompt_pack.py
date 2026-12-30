"""The business pack, and the one of companies made in the studio, name no sector.

Gherkin: tests/features/business_prompt_pack.feature,
tests/features/review_as_drawn_ae0706.feature and
tests/features/companies_from_the_studio_ae0801.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.agents.prompts.pack_manifest import load_pack
from rag_backend.agents.prompts.registry import render_scoped_prompt
from rag_backend.application.services.carousel.instruction_context_loader import (
    CarouselInstructionContextLoader,
    InstructionContextRequest,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
    render_presentation_policy_context,
    render_quality_rubric,
)
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.models.prompt_scope import PackVoice, PromptScope
from rag_backend.modules.business_profile.constants import AVAILABLE_PROMPT_PACKS

_PACK = "business/v6"
_STUDIO = "studio/v2"
_EDUCATIONAL = ("hook", "overview", "rule", "rule", "rule", "twist", "save", "cta")
_NEWS = ("hook", "news", "impact", "impact", "impact", "twist", "verdict", "cta")
_FORBIDDEN = re.compile(
    r"segur(o|os|ad[oa]|adora)\b|ap[óo]lice|susep|benefici[áa]ri|sinistro|corretor"
    r"|pedro|marins|radar ia|\bIA\b|claude|cursor|copilot|openai|github|programador"
    r"|desenvolvedor|software|c[óo]digo-fonte|deploy|cyberpunk|anecdote|strong opinion",
    re.IGNORECASE,
)
_RETAIL = PackVoice(
    profile_name="Mercado Aurora", forbidden_phrases=("preço imperdível",)
)
_COMMON: dict[str, object] = {
    "topic": "Troca de produto comprado na loja",
    "audience": "Clientes de mercado de bairro",
    "brief": "Explicar o prazo de troca",
    "sources": "[S1] Prazo de 30 dias para produto não durável.",
}


_WRITING = [
    prompt.capability
    for prompt in load_pack(_PACK).prompts
    if prompt.capability
    not in {
        PromptCapability.PERSONA_ENFORCE,
        PromptCapability.PERSONA_EVALUATE,
        PromptCapability.SLIDE_FIX,
    }
]


def _contract(version: str) -> str:
    return render_presentation_policy_context(load_presentation_policy(version))


def _values(capability: PromptCapability, role: str) -> dict[str, object]:
    version = "educational_v1"
    policy = load_presentation_policy(version)
    if capability is PromptCapability.HOOK:
        return dict(_COMMON)
    if capability is PromptCapability.OUTLINE:
        return {
            **_COMMON,
            "roles": _EDUCATIONAL,
            "slide_count": 8,
            "locale": "pt",
            "phase": "outline",
            "presentation_policy_context": _contract(version),
        }
    if capability is PromptCapability.CONTENT:
        return {
            "slide_number": 3,
            "title": "O prazo depende do produto",
            "key_points": "Nota fiscal na mão",
            "role": role,
            "hook_text": "A nota sumiu. E agora?",
            "locale": "pt",
            "phase": "content",
            "presentation_policy_context": _contract(version),
            "persona_context": "Frases curtas.",
            "quality_rubric": render_quality_rubric(policy, "content"),
            "slide_limits": "heading: 64",
        }
    if capability is PromptCapability.CAPTION:
        return {
            "title": "Troca",
            "slide_headings": [(1, "A nota sumiu. E agora?")],
            "cta_goal": "follow",
        }
    if capability is PromptCapability.VOICE_REWRITE:
        return {
            "style_guide": "Frases curtas.",
            "title": "A troca pede a nota",
            "facts": ("A nota prova a compra.",),
            "slide_json": "{}",
        }
    return {
        "slides_json": "[]",
        "quality_rubric": render_quality_rubric(policy, "translation"),
    }


def _render(capability: PromptCapability, role: str = "rule", pack: str = _PACK) -> str:
    scope = PromptScope(pack=pack, mode="educational", voice=_RETAIL)
    return render_scoped_prompt(scope, capability, _values(capability, role)).text


# Scenario: The pack is not tied to insurance
# Scenario: No text of a company speaks of another trade
@pytest.mark.parametrize("pack", [_PACK, _STUDIO])
@pytest.mark.parametrize("capability", _WRITING)
def test_every_prompt_is_free_of_sector_and_person(
    capability: PromptCapability, pack: str
) -> None:
    for role in dict.fromkeys([*_EDUCATIONAL, *_NEWS]):
        text = _render(capability, role, pack)
        assert _FORBIDDEN.findall(text) == []


# Scenario: The profile speaks in every writing prompt
@pytest.mark.parametrize("pack", [_PACK, _STUDIO])
@pytest.mark.parametrize("capability", ["hook", "outline", "content", "caption"])
def test_the_profile_is_in_every_writing_prompt(capability: str, pack: str) -> None:
    text = _render(PromptCapability(capability), pack=pack)
    assert "<empresa>\nMercado Aurora\n</empresa>" in text
    assert "<proibidas>\npreço imperdível\n</proibidas>" in text


# Scenario: The instructions follow the pack
@pytest.mark.parametrize("phase", ["outline", "content"])
def test_the_instructions_follow_the_pack(phase: str) -> None:
    def load(pack: str) -> str:
        request = InstructionContextRequest(
            phase=phase, locale="pt", policy_version="educational_v1", pack=pack
        )
        return CarouselInstructionContextLoader.load(request).instruction

    business = load(_PACK)
    assert _FORBIDDEN.findall(business) == []
    assert "## Phase skill" in business
    assert "truncated" not in business
    default = InstructionContextRequest(
        phase=phase, locale="pt", policy_version="educational_v1"
    )
    legacy = CarouselInstructionContextLoader.load(default).instruction
    assert load("legacy") == legacy
    assert _FORBIDDEN.search(legacy)


# Scenario: A company made in the studio gets its whole carousel written
@pytest.mark.parametrize("phase", ["outline", "content"])
@pytest.mark.parametrize("pack", sorted(AVAILABLE_PROMPT_PACKS))
def test_every_pack_a_profile_may_name_has_its_instructions(
    pack: str, phase: str
) -> None:
    request = InstructionContextRequest(
        phase=phase, locale="pt", policy_version="educational_v1", pack=pack
    )
    assert (
        "## Phase skill" in CarouselInstructionContextLoader.load(request).instruction
    )


# Scenario: A low slide of a company made in the studio is said again
@pytest.mark.parametrize("person", [True, False])
def test_the_studio_says_a_low_slide_again_in_its_voice(*, person: bool) -> None:
    voice = replace(_RETAIL, speaks_as_person=person)
    text = render_scoped_prompt(
        PromptScope(pack=_STUDIO, mode="educational", voice=voice),
        PromptCapability.VOICE_REWRITE,
        {
            "style_guide": "Frases curtas.",
            "title": "A troca pede a nota",
            "facts": ("A nota prova a compra.",),
            "slide_json": "{}",
        },
    ).text
    assert ("um conselho não vira um hábito" in " ".join(text.split())) is person
    assert ('A empresa pode dizer "nós"' in text) is not person
    assert _FORBIDDEN.findall(text) == []


# Scenario: Advice does not become a habit of who signs
def test_a_person_of_the_studio_speaks_to_the_reader() -> None:
    voice = replace(_RETAIL, speaks_as_person=True)
    scope = PromptScope(pack=_STUDIO, mode="educational", voice=voice)
    values = _values(PromptCapability.CONTENT, "rule")
    text = render_scoped_prompt(scope, PromptCapability.CONTENT, values).text
    assert 'nunca "eu evito o sol direto"' in text


# Scenario: A company made in the studio offers curiosities
def test_the_studio_pack_knows_the_slides_of_curiosities() -> None:
    scope = PromptScope(pack=_STUDIO, mode="curiosities", voice=_RETAIL)
    values = _values(PromptCapability.OUTLINE, "fact")
    roles = ("hook", "fact", "fact", "fact", "fact", "fact", "recap", "cta")
    text = render_scoped_prompt(
        scope, PromptCapability.OUTLINE, {**values, "roles": roles}
    ).text
    for expected in ("- fact:", "- recap:", "obrigatório em fact", "source_id"):
        assert expected in text
    assert "- save:" not in text
    fact = _render(PromptCapability.CONTENT, "fact", _STUDIO)
    recap = _render(PromptCapability.CONTENT, "recap", _STUDIO)
    assert "o que o torna inesperado" in fact
    assert "Os fatos para guardar" not in fact
    assert "Os fatos para guardar" in recap


# Scenario: A rule asks for its source
def test_only_a_rule_deck_asks_for_a_citation() -> None:
    scope = PromptScope(pack=_PACK, mode="news_analysis", voice=_RETAIL)
    values = _values(PromptCapability.OUTLINE, "rule")
    news = render_scoped_prompt(
        scope, PromptCapability.OUTLINE, {**values, "roles": _NEWS}
    ).text
    assert "source_id" not in news
    assert "- verdict:" in news
    assert "source_id" in _render(PromptCapability.OUTLINE)


# Scenario: Slides with points are asked for their source
def test_the_outline_asks_slides_with_points_for_a_source() -> None:
    asked = _render(PromptCapability.OUTLINE)
    assert "Qualquer outro slide que diz o que uma lei" in asked
    assert "Em overview e save, uma só\n" in asked
