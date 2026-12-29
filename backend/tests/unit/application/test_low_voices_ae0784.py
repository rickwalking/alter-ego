"""One more try at the slides that do not sound like their persona.

Gherkin: tests/features/studio_modes_ae0784.feature
"""

from __future__ import annotations

import json

import pytest

from rag_backend.application.services.carousel.low_voices import (
    LowVoices,
    raise_low_voices,
)
from rag_backend.application.services.carousel.slide_fix_service import _with_source
from rag_backend.application.services.carousel.slide_fix_types import SlideTarget
from rag_backend.application.services.carousel.slide_plan import planned_facts
from rag_backend.application.services.carousel_template.prompts import (
    build_slide_fix_prompt,
)
from rag_backend.domain.constants.persona import PERSON_TEXT_KEY
from rag_backend.domain.kept_facts import keeps_facts
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.domain.models.spoken_slide import SpokenSlide

pytestmark = pytest.mark.unit

STORY = PromptScope(mode="story")
FLAT = "Chagas prosseguiu com Belisário Pena em 1912."
SAID = "Repare: em 1912, Chagas seguiu ao lado de Belisário Pena."
PLAN = "Chagas viajou com Belisário Pena em 1912"
OUTLINE = [
    {"slide_index": 1, "title": "A capa", "key_points": ["Uma doença"]},
    {"slide_index": 2, "title": "A viagem", "key_points": [PLAN]},
]
POINT = {"icon_name": "Map", "title": "Foi longe", "body": "Pelo interior."}
NEW_POINT = {"title": "Ele foi longe.", "body": "Rodou o interior."}


class _Speaker:
    """Gives one answer, and keeps what it was asked."""

    def __init__(self, answer: str | Exception) -> None:
        self.asked: list[SpokenSlide] = []
        self._answer = answer

    async def say_again(self, slide: SpokenSlide) -> str:
        self.asked.append(slide)
        if isinstance(self._answer, Exception):
            raise self._answer
        return self._answer


def _answer(body: str = SAID, points: object = ()) -> str:
    return json.dumps({"body": body, "points": points})


def _command(speaker: _Speaker, **changes: object) -> LowVoices:
    draft = {"slide_index": 2, "title": "A viagem", "draft_text": FLAT}
    entry = {"overall": 41.0, "suggestions": ["Fale com quem lê"]}

    async def scorer(_drafts: object, _previous: object) -> dict[str, object]:
        new = {"slide_1": {"overall": 90.0}, "slide_2": changes.get("new", entry_new)}
        return {"persona_scores": new}

    entry_new = {"overall": 83.0}
    return LowVoices(
        agent=speaker,
        prompts=changes.get("prompts", STORY),
        outline=OUTLINE,
        updates={
            "slide_drafts": [
                {"slide_index": 1, "title": "A capa", "draft_text": "Tudo bem."},
                {**draft, **dict(changes.get("draft", {}))},
            ],
            "persona_scores": {
                "slide_1": {"overall": 90.0},
                "slide_2": {**entry, **dict(changes.get("entry", {}))},
            },
        },
        scorer=scorer,
        scope=changes.get("scope"),
        concurrency=2,
    )


# Scenario: A slide without the voice gets one more try
async def test_only_the_low_slide_is_said_again() -> None:
    speaker = _Speaker(_answer())
    updates = await raise_low_voices(_command(speaker))
    assert [slide.title for slide in speaker.asked] == ["A viagem"]
    assert speaker.asked[0].facts == ("A viagem", PLAN)
    assert speaker.asked[0].notes == ("Fale com quem lê",)
    assert [each["draft_text"] for each in updates["slide_drafts"]] == [
        "Tudo bem.",
        SAID,
    ]
    assert updates["persona_scores"]["slide_2"] == {"overall": 83.0}


# Scenario: A slide without the voice gets one more try
async def test_the_points_are_said_again_too() -> None:
    speaker = _Speaker(_answer(points=[NEW_POINT]))
    command = _command(speaker, draft={"summary_points": [POINT]})
    updates = await raise_low_voices(command)
    assert "Foi longe" in speaker.asked[0].texts_json
    assert updates["slide_drafts"][1]["summary_points"] == [
        {"icon_name": "Map", "title": "Ele foi longe", "body": "Rodou o interior."}
    ]


# Scenario: A slide without the voice gets one more try
@pytest.mark.parametrize(
    "changes",
    [
        {"new": {"overall": 41.0}},
        {"new": None},
        {"entry": {PERSON_TEXT_KEY: "mark"}},
        {"entry": {"overall": 70.0}},
        {"entry": {"overall": None}},
        {"scope": frozenset({1})},
        {"draft": {"summary_points": [POINT]}},
    ],
)
async def test_the_slide_stays(changes: dict[str, object]) -> None:
    assert await raise_low_voices(_command(_Speaker(_answer()), **changes)) == {}


# Scenario: A rewrite keeps the names and the numbers
@pytest.mark.parametrize(
    "answer",
    [
        RuntimeError("no model"),
        "no json",
        _answer(""),
        _answer("Repare: em 1912, Chagas seguiu viagem."),
        _answer(SAID + " Oswaldo Cruz e Carlos Chagas aprovaram."),
        _answer(points=[NEW_POINT]),
    ],
)
async def test_an_answer_that_cannot_be_used(answer: str | Exception) -> None:
    assert await raise_low_voices(_command(_Speaker(answer))) == {}


# Scenario: The personas of the older modes keep their guide
async def test_the_older_modes_get_no_try() -> None:
    speaker = _Speaker(_answer())
    older = _command(speaker, prompts=PromptScope(mode="news_analysis"))
    assert await raise_low_voices(older) == {}
    assert speaker.asked == []


# Scenario: A rewrite keeps the names and the numbers
@pytest.mark.parametrize(
    ("after", "kept"),
    [
        (SAID, True),
        ("Em 1912 Chagas foi com Belisário Pena a Lassance.", True),
        ("Em 1912 Chagas foi com Belisário Pena a Manaus.", False),
        ("Em 1913 Chagas foi com Belisário Pena.", False),
        ("Em 1912 Chagas foi com um colega.", False),
    ],
)
def test_what_a_rewrite_may_change(after: str, kept: bool) -> None:
    assert keeps_facts(FLAT, after, ["Eles foram a Lassance"]) is kept


# Scenario: The fix of a slide knows its plan
def test_the_fix_gets_the_plan_of_an_added_mode() -> None:
    target = SlideTarget(slide_index=2, record={}, issues=())
    state = {"outline": OUTLINE}
    assert _with_source(target, state, STORY).source == f"A viagem\n{PLAN}"
    assert not _with_source(target, state, PromptScope(mode="news_analysis")).source
    assert planned_facts({"outline": ["x"]}, 2) == ""


# Scenario: The fix of a slide knows its plan
def test_the_fix_of_an_added_mode_has_its_own_prompt() -> None:
    variables: dict[str, object] = {
        "slide_index": 2,
        "slide_type": "content",
        "role": "event",
        "slide_json": "{}",
        "issues": ["voice"],
        "style_guide": "Frases curtas.",
        "quality_rubric": "rubrica",
        "source": PLAN,
        "voice_floor": 70,
        "heading_max_characters": 64,
        "body_max_characters": 200,
    }
    text = build_slide_fix_prompt(variables, STORY)
    assert PLAN in text
    assert "no meu trabalho" not in text
