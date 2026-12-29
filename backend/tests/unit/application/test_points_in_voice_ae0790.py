"""The points of a list slide are written and corrected in the persona's voice.

Gherkin: tests/features/list_slides_fit_ae0790.feature
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.persona_agent import PersonaAgent
from rag_backend.agents.written_points import points_request
from rag_backend.application.services.carousel.owner_autofix_plan import (
    AutofixContext,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.application.services.carousel.slide_fix_loop import (
    LoopContext,
    fix_slide,
)
from rag_backend.application.services.carousel.slide_fix_points import (
    voice_point_issues,
    with_numbers_kept,
)
from rag_backend.application.services.carousel.slide_fix_types import (
    DeckContext,
    SlideFixSettings,
    SlideFixTools,
    SlideIssue,
    SlideTarget,
)
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.pov_prompts import SlidePolicyContext
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    prod_slides,
)

pytestmark = pytest.mark.unit

_VOICE = SlideIssue(code="voice_score_low", message="low")
_OTHER = SlideIssue(code="body_too_long", message="long", locale="pt", field="body")
_LOCALES = {"pt": "presentation_pt", "en": "presentation_en"}
_POINTS = {
    "pt": [
        {"title": "Leite aos poucos", "body": "Acrescente 200 ml de leite devagar."},
        {"title": "Fogo baixo", "body": "O fogo alto forma bolhas na massa."},
        {"title": "Menos ar", "body": "A mistura rápida incorpora ar."},
    ],
    "en": [
        {"title": "Milk bit by bit", "body": "Add 200 ml of milk slowly."},
        {"title": "Low heat", "body": "High heat forms bubbles in the batter."},
        {"title": "Less air", "body": "Fast mixing adds air."},
    ],
}
_SAID = {
    "pt": [
        {"title": "Leite aos poucos", "body": "Eu coloco 200 ml de leite devagarinho."},
        {"title": "Fogo baixo", "body": "Gente, fogo alto enche a massa de bolhas."},
        {"title": "Menos ar", "body": "Eu mexo com calma para não entrar ar."},
    ],
    "en": [
        {"title": "Milk bit by bit", "body": "I add 200 ml of milk nice and slow."},
        {
            "title": "Low heat",
            "body": "Folks, high heat fills the batter with bubbles.",
        },
        {"title": "Less air", "body": "I stir calmly to keep the air out."},
    ],
}


def _persona() -> PersonaProfile:
    return PersonaProfile(
        name="Dona Teste",
        preferred_phrases=["minha querida"],
        opinion_expression="Na minha cozinha eu faço assim.",
    )


def _policy(role: str) -> SlidePolicyContext:
    return SlidePolicyContext(
        policy_version="hero_lower_third_v5", slide_count=7, role=role
    )


def _record() -> dict[str, object]:
    slide = next(
        each
        for each in copy.deepcopy(prod_slides())
        if isinstance(shown := each["presentation_pt"], dict)
        and shown["slide_type"] == "summary"
    )
    for locale, key in _LOCALES.items():
        shown = slide[key]
        assert isinstance(shown, dict)
        slide[key] = {**shown, "summary_points": copy.deepcopy(_POINTS[locale])}
    return slide


def _points(record: dict[str, object], locale: str) -> list[dict[str, str]]:
    shown = record[_LOCALES[locale]]
    assert isinstance(shown, dict)
    return list(shown["summary_points"])


def _target(*issues: SlideIssue) -> SlideTarget:
    record = _record()
    index = record["slide_index"]
    assert isinstance(index, int)
    return SlideTarget(slide_index=index, record=record, issues=issues, score=35.0)


@dataclass
class _Rewriter:
    answer: str
    prompts: list[str] = field(default_factory=list)

    async def rewrite(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.answer


@dataclass
class _Judge:
    """Passes a slide only when its points are said in the voice."""

    texts: list[str] = field(default_factory=list)

    async def score(self, text: str) -> float:
        self.texts.append(text)
        return 84.0 if "Gente, fogo alto" in text else 35.0


def _context(rewriter: _Rewriter, judge: _Judge) -> LoopContext:
    policy = load_presentation_policy(POLICY_V4)
    return LoopContext(
        deck=DeckContext(
            records=[_record()],
            policy_version=POLICY_V4,
            autofix=AutofixContext(policy=policy),
            scored=True,
        ),
        tools=SlideFixTools(rewriter=rewriter, scorer=judge, style_guide="G"),
        settings=SlideFixSettings(attempts=1, escalation_attempts=0),
    )


@pytest.mark.parametrize("role", ["news", "verdict"])
async def test_the_writer_gets_the_voice_for_the_points(role: str) -> None:
    """Scenario: The points are asked for in the voice of the persona"""
    get_ai_response_cache().clear()
    llm = AsyncMock()
    llm.bind = MagicMock(return_value=llm)
    llm.ainvoke.return_value = MagicMock(
        content=json.dumps({"draft_text": "Olhe estes pontos.", "points": _SAID["pt"]})
    )
    draft = await ContentDraftAgent(llm).draft_slide(
        2, "t", ["p"], _persona(), policy=_policy(role)
    )
    asked = str(llm.ainvoke.call_args_list[0].args[0][0].content)
    guide = PersonaAgent(_persona(), llm, LEGACY_SCOPE).style_guide().strip()
    assert guide in asked.split("<persona_voice>")[1]
    assert "Na minha cozinha eu faço assim." in guide
    assert "Keep every name and\n  number" in asked
    assert "a whole sentence, inside the item limits" in asked
    assert draft["summary_points" if role == "news" else "actions"] == _SAID["pt"]


def test_without_a_persona_no_voice_is_asked() -> None:
    """Scenario: The points are asked for in the voice of the persona"""
    asked = points_request(LEGACY_SCOPE, _policy("news"))
    assert "Points (required on this slide)" in asked
    assert "Voice of the points" not in asked
    assert "persona_voice" not in asked


async def test_the_correction_says_the_points_again() -> None:
    """Scenario: A low voice score names the points to the correction"""
    answer = {locale: {"summary_points": _SAID[locale]} for locale in _LOCALES}
    rewriter, judge = _Rewriter(json.dumps(answer, ensure_ascii=False)), _Judge()
    result = await fix_slide(_target(_VOICE), _context(rewriter, judge))
    (asked,) = rewriter.prompts
    assert "- voice_points (slide summary_points): The voice score reads" in asked
    assert 'Return summary_points in "pt" and "en" too' in asked
    assert "same facts, names and numbers" in asked
    assert result.fixed
    assert _points(result.record, "pt") == _SAID["pt"]
    assert _points(result.record, "en") == _SAID["en"]
    assert "Eu mexo com calma para não entrar ar." in judge.texts[0]


async def test_neutral_points_still_fail() -> None:
    """Scenario: A low voice score names the points to the correction"""
    answer = json.dumps({"pt": {"body": "Gente, olhem estes pontos com calma."}})
    result = await fix_slide(
        _target(_VOICE), _context(_Rewriter(answer), judge := _Judge())
    )
    assert not result.fixed
    assert "A mistura rápida incorpora ar." in judge.texts[0]


def test_another_check_does_not_ask_for_the_voice() -> None:
    """Scenario: A slide held by another check is not asked for its points"""
    assert voice_point_issues(_target(_OTHER)) == ()
    assert len(voice_point_issues(_target(_OTHER, _VOICE))) == 1


def test_a_slide_without_points_has_none_to_name() -> None:
    record: dict[str, object] = {"presentation_pt": {"summary_points": []}}
    target = SlideTarget(slide_index=3, record=record, issues=(_VOICE,))
    assert voice_point_issues(target) == ()
    assert with_numbers_kept(target, {"presentation_pt": None}) == {
        "presentation_pt": None
    }


@pytest.mark.parametrize("locale", ["pt", "en"])
def test_a_point_with_another_number_stays(locale: str) -> None:
    """Scenario: A corrected point keeps its numbers"""
    said = _record()
    for each, key in _LOCALES.items():
        shown = said[key]
        assert isinstance(shown, dict)
        shown["summary_points"] = copy.deepcopy(_SAID[each])
    first = _points(said, locale)[0]
    first["body"] = first["body"].replace("200", "300")
    kept = with_numbers_kept(_target(_VOICE), said)
    for each in _LOCALES:
        assert _points(kept, each) == [_POINTS[each][0], *_SAID[each][1:]]
    assert with_numbers_kept(_target(_VOICE, _OTHER), said) is said
