"""One more try at the slides that do not sound like their persona.

Gherkin: tests/features/studio_modes_ae0784.feature
"""

from __future__ import annotations

import json
from dataclasses import replace

import pytest
from structlog.testing import capture_logs

from rag_backend.application.services.carousel.instruction_context_loader import (
    SlideLimitsRequest,
)
from rag_backend.application.services.carousel.low_voices import (
    LowVoices,
    raise_low_voices,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.services.carousel.slide_fix_service import _with_source
from rag_backend.application.services.carousel.slide_fix_types import SlideTarget
from rag_backend.application.services.carousel.slide_plan import planned_facts
from rag_backend.application.services.carousel.voice_room import voice_room
from rag_backend.application.services.carousel_template.prompts import (
    build_slide_fix_prompt,
)
from rag_backend.domain.constants.persona import PERSON_TEXT_KEY
from rag_backend.domain.kept_facts import (
    FactChanges,
    KnownFacts,
    changed_facts,
    keeps_facts,
)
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
    """Gives its answers in turn, the last one again, and keeps what it was asked."""

    def __init__(self, *answers: str | Exception) -> None:
        self.asked: list[SpokenSlide] = []
        self._answers = list(answers)

    async def say_again(self, slide: SpokenSlide) -> str:
        self.asked.append(slide)
        at = min(len(self.asked), len(self._answers)) - 1
        answer = self._answers[at]
        if isinstance(answer, Exception):
            raise answer
        return answer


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
        policy_version=str(changes.get("policy_version", "")),
        project_id="project-1",
        checker=changes.get("checker"),
    )


# Scenario: A slide without the voice is said again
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


# Scenario: A low slide of a company made in the studio is said again
async def test_a_company_of_the_studio_gets_the_tries_too() -> None:
    speaker = _Speaker(_answer())
    scope = PromptScope(pack="studio/v1", mode="educational")
    updates = await raise_low_voices(_command(speaker, prompts=scope))
    assert updates["persona_scores"]["slide_2"] == {"overall": 83.0}


# Scenario: A slide without the voice is said again
async def test_the_points_are_said_again_too() -> None:
    speaker = _Speaker(_answer(points=[NEW_POINT]))
    command = _command(speaker, draft={"summary_points": [POINT]})
    updates = await raise_low_voices(command)
    assert "Foi longe" in speaker.asked[0].texts_json
    assert updates["slide_drafts"][1]["summary_points"] == [
        {"icon_name": "Map", "title": "Ele foi longe", "body": "Rodou o interior."}
    ]


# Scenario: A slide without the voice is said again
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


# Scenario: A slide without the voice is said again
async def test_the_second_try_knows_what_the_first_one_lost() -> None:
    lost = "Repare: em 1912, Chagas viajou a Manaus."
    speaker = _Speaker(_answer(lost), _answer())
    updates = await raise_low_voices(_command(speaker))
    first, second, *_rest = speaker.asked
    assert (first.tried, bool(first.changes)) == ("", False)
    assert lost in second.tried
    assert second.changes == FactChanges(("Belisário", "Pena"), ("Manaus",))
    assert updates["slide_drafts"][1]["draft_text"] == SAID


# Scenario: A slide without the voice is said again
async def test_a_better_text_under_the_limit_is_tried_again() -> None:
    speaker = _Speaker(_answer())
    new = {"overall": 60.0, "suggestions": ["Explique mais"]}
    updates = await raise_low_voices(_command(speaker, new=new))
    assert [slide.notes for slide in speaker.asked] == [
        ("Fale com quem lê",),
        ("Explique mais",),
        ("Explique mais",),
    ]
    assert SAID in speaker.asked[1].texts_json
    assert updates["persona_scores"]["slide_2"] == new


# Scenario: A slide without the voice is said again
async def test_the_try_knows_how_long_the_text_may_be() -> None:
    speaker = _Speaker(_answer())
    version = create_time_policy_version("story")
    await raise_low_voices(_command(speaker, policy_version=version))
    assert "body" in speaker.asked[0].limits


LONG = FLAT + " " + "Eles foram de trem por muitas cidades do interior." * 4


# Scenario: A text is judged at the length it will have
async def test_a_text_that_does_not_fit_is_not_judged() -> None:
    speaker = _Speaker(_answer(SAID + LONG[len(FLAT) :]), _answer())
    version = create_time_policy_version("story")
    with capture_logs() as logs:
        updates = await raise_low_voices(_command(speaker, policy_version=version))
    assert speaker.asked[1].excess[0].startswith("body: ")
    assert [(each["outcome"], each["project_id"], each["after"]) for each in logs] == [
        ("too_long", "project-1", None),
        ("kept", "project-1", 83.0),
    ]
    assert updates["slide_drafts"][1]["draft_text"] == SAID


# Scenario: A text is judged at the length it will have
@pytest.mark.parametrize(
    ("before", "after", "replaced"),
    [(60.0, 55.0, True), (72.0, 71.0, True), (72.0, 65.0, False)],
)
async def test_a_text_too_long_gives_way_to_one_that_fits(
    before: float, after: float, replaced: bool
) -> None:
    command = _command(
        _Speaker(_answer("Repare: Chagas foi com Belisário Pena.")),
        policy_version=create_time_policy_version("story"),
        draft={"draft_text": LONG},
        entry={"overall": before},
        new={"overall": after},
    )
    assert bool(await raise_low_voices(command)) is replaced


# Scenario: A text is judged at the length it will have
def test_the_points_have_a_limit_too() -> None:
    version = create_time_policy_version("curiosities")
    room = voice_room(
        SlideLimitsRequest(policy_version=version, slide_number=7, slide_count=8)
    )
    long = {"title": "Curto", "body": "a" * 91}
    assert room.excess({"summary_points": [long]}) == ("summary_points[].body: 91/90",)
    nowhere = SlideLimitsRequest(policy_version=version, slide_number=99, slide_count=8)
    assert voice_room(nowhere).excess({"draft_text": LONG}) == ()


# Scenario: A new text is read for made-up experiences too
@pytest.mark.parametrize("corrected", [True, False])
async def test_a_new_text_is_checked_and_scored_again(corrected: bool) -> None:
    asked: list[frozenset[int]] = []
    told = "Em 1912, Chagas foi com Belisário Pena."

    async def checker(drafts: list[object], slides: frozenset[int]) -> list[object]:
        asked.append(slides)
        return [drafts[0], {**drafts[1], "draft_text": told}] if corrected else drafts

    updates = await raise_low_voices(_command(_Speaker(_answer()), checker=checker))
    assert asked == [frozenset({2})]
    last = updates["slide_drafts"][1]["draft_text"]
    assert last == (told if corrected else SAID)
    assert updates["persona_scores"]["slide_2"]["overall"] == 83.0


# Scenario: A slide without the voice is said again
async def test_scores_that_are_missing_change_nothing() -> None:
    command = _command(_Speaker(_answer()))
    assert await raise_low_voices(replace(command, updates={})) == {}


# Scenario: A rewrite keeps the names and the numbers
def test_the_cover_says_the_full_name_of_a_person() -> None:
    after = "Em 1912, Carlos Chagas foi com Belisário Pena."
    cover = KnownFacts((), ("Carlos Chagas achou uma doença em 1909",))
    assert not changed_facts(FLAT, after, cover)
    assert changed_facts(FLAT, after, KnownFacts(())).added == ("Carlos",)
    assert changed_facts(FLAT, after + " Foi em 1909.", cover).added == ("1909",)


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
