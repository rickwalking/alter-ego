"""A round on the slide plan keeps what nobody asked to change.

Gherkin: tests/features/feedback_rounds_ae0745.feature
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.carousel_outline_park import dropped_outline_updates
from rag_backend.application.services.carousel import outline_step as subject
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.outline_normalize import (
    normalize_editorial_outline,
    stamp_outline_roles,
)
from rag_backend.application.services.carousel.outline_step import (
    OutlineStep,
    plan_outline,
    slides_allowed,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_OUTLINE
from rag_backend.domain.constants.content_mode import CONTENT_MODE_NEWS_ANALYSIS
from rag_backend.domain.models.outline_revision import (
    OutlineRevision,
    OutlineRevisionRequest,
)
from rag_backend.domain.round_answer import RoundOutcome, answer_at, outcome_at
from rag_backend.domain.source_standing import RIVAL_LABEL

pytestmark = pytest.mark.unit

_COUNT = 7


def _plan(word: str = "Plano") -> list[dict[str, object]]:
    return normalize_editorial_outline([
        {"title": f"{word} {number}", "key_points": [f"Ponto {number}"]}
        for number in range(1, _COUNT + 1)
    ])


class _Planner:
    """Rewrites the slides it is told to, whatever the person asked."""

    def __init__(self, *rewrites: int, refused: bool = False, said: str = "") -> None:
        self._rewrites, self._refused, self._said = rewrites, refused, said
        self.requests: list[OutlineRevisionRequest] = []

    async def revise_outline(self, request: OutlineRevisionRequest) -> OutlineRevision:
        self.requests.append(request)
        slides = [
            {**slide, "title": f"Novo {position}"}
            if position in self._rewrites
            else slide
            for position, slide in enumerate(request.slides, 1)
        ]
        return OutlineRevision(slides, self._rewrites, self._said, self._refused)


def _step(planner: object, **changes: object) -> OutlineStep:
    given = EditorialWorkflowStartInput(
        topic="Meta e jornais", audience="devs", brief="b", sources=[]
    )
    base = OutlineStep(agent=planner, workflow_input=given)
    return replace(base, **changes)


def _state(*notes: str, plan: list[dict[str, object]] | None = None) -> dict:
    return {
        "project_id": "p1",
        "outline": [],
        "outline_in_revision": plan or _plan(),
        "phase_feedback": {PHASE_OUTLINE: list(notes)},
    }


async def test_the_rest_of_the_plan_is_identical() -> None:
    # Scenario: Only the asked slide of the plan changes
    planner = _Planner(2, said="Troquei o caso do slide 2.")
    updates = await plan_outline(_step(planner), _state("O slide 2 está errado"))

    outline = updates["outline"]
    assert outline[1]["title"] == "Novo 2"
    assert [s for i, s in enumerate(outline) if i != 1] == [
        s for i, s in enumerate(_plan()) if i != 1
    ]
    answer = answer_at(updates, PHASE_OUTLINE)
    assert answer["outcome"] == RoundOutcome.CHANGED
    assert answer["slides"] == [2]
    assert answer["said"] == "Troquei o caso do slide 2."
    assert updates["outline_in_revision"] == []


async def test_the_named_slides_that_stayed_are_told() -> None:
    # Scenario: The planner names the slides that stayed
    updates = await plan_outline(_step(_Planner(2)), _state("Mude os slides 2 e 4"))
    answer = answer_at(updates, PHASE_OUTLINE)
    assert (answer["slides"], answer["stayed"]) == ([2], [4])
    assert answer["outcome"] == RoundOutcome.PARTLY
    updates = await plan_outline(_step(_Planner()), _state("Mude os slides 2 e 4"))
    assert answer_at(updates, PHASE_OUTLINE)["stayed"] == []


async def test_a_number_that_no_slide_of_the_plan_has_is_told() -> None:
    # Scenario: A number that no slide has is told
    updates = await plan_outline(
        _step(_Planner(2)), _state("Mude o slide 2 e apague o slide 99")
    )
    answer = answer_at(updates, PHASE_OUTLINE)
    assert (answer["stayed"], answer["unknown"]) == ([], [99])
    assert answer["outcome"] == RoundOutcome.PARTLY


@pytest.mark.parametrize(
    ("wish", "changed"),
    [
        # Scenario: A slide the person wants left alone stays
        ("Corrija o ano. Não mexa nos slides 3 e 4.", [2, 5]),
        # Scenario: Leaving the rest alone limits the round to the named slides
        ("Corrija o slide 2 e não mexa no resto.", [2]),
        ("Fix slide 2 and leave the others as they are", [2]),
        ("Cadê o chatbot? Responda já no slide 2.", [2, 3, 5]),
    ],
)
async def test_what_the_person_wants_left_alone_stays(
    wish: str, changed: list[int]
) -> None:
    updates = await plan_outline(_step(_Planner(2, 3, 5)), _state(wish))
    assert answer_at(updates, PHASE_OUTLINE)["slides"] == changed
    titles = [slide["title"] for slide in updates["outline"]]
    assert titles == [
        f"Novo {n}" if n in changed else f"Plano {n}" for n in range(1, 8)
    ]


def test_a_note_without_slides_may_reach_the_whole_plan() -> None:
    assert slides_allowed("Mais direto", 3) == {1, 2, 3}
    assert slides_allowed("Deixe o resto", 3) == {1, 2, 3}


async def test_earlier_wishes_are_told_along() -> None:
    # Scenario: Wishes of earlier rounds stay in force
    planner = _Planner(2)
    state = _state("Cite o chatbot", "Mais curto")
    state["round_answers"] = {PHASE_OUTLINE: {"outcome": "changed", "notes": 1}}
    await plan_outline(_step(planner), state)
    assert planner.requests[0].wish == "Mais curto"
    assert planner.requests[0].earlier == ("Cite o chatbot",)


@pytest.mark.parametrize(
    ("planner", "outcome"),
    [
        (_Planner(refused=True, said="São sempre 7."), RoundOutcome.UNCHANGED),
        (_Planner(2, refused=True, said="Só o 2."), RoundOutcome.PARTLY),
    ],
)
async def test_a_refused_wish_is_answered(
    planner: _Planner, outcome: RoundOutcome
) -> None:
    # Scenario: A wish the planner cannot meet is answered
    updates = await plan_outline(_step(planner), _state("Só 5 slides"))
    assert outcome_at(updates, PHASE_OUTLINE) is outcome
    assert answer_at(updates, PHASE_OUTLINE)["said"]
    assert len(updates["outline"]) == _COUNT


async def test_words_without_a_change_ask_the_person_back() -> None:
    # Scenario: An agent only asks back
    updates = await plan_outline(_step(_Planner(said="Qual ano?")), _state("Corrija"))
    assert outcome_at(updates, PHASE_OUTLINE) is RoundOutcome.QUESTION


def _role_brief(hook_text: str = "") -> ContentModeBrief:
    return ContentModeBrief(
        content_mode=CONTENT_MODE_NEWS_ANALYSIS,
        policy=load_presentation_policy("hero_lower_third_v4"),
        hook_text=hook_text,
        cta_sentence="Siga a página",
    )


async def test_a_new_opening_replaces_the_picked_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Scenario: A new opening asked for replaces the picked one
    brief = _role_brief("Escolhida")
    raw = [{"title": f"T{n}", "key_points": ["a"]} for n in brief.policy.slides]
    plan = normalize_editorial_outline(stamp_outline_roles(raw, brief.policy))
    plan[0].update(title="Escolhida", hook_candidates=["Escolhida", "Outra"])
    project = SimpleNamespace(hook_text="Escolhida")
    monkeypatch.setattr(
        subject, "load_carousel_project", AsyncMock(return_value=project)
    )
    db = AsyncMock()

    updates = await plan_outline(
        _step(_Planner(1), brief=brief, db=db), _state("Outro título", plan=plan)
    )

    first = updates["outline"][0]
    assert first["title"] == "Novo 1"
    assert first["hook_candidates"] == ["Novo 1", "Outra"]
    assert project.hook_text is None
    db.flush.assert_awaited_once()


async def test_the_last_slide_keeps_its_goal_in_sight() -> None:
    planner = _Planner()
    brief = _role_brief()
    raw = [{"title": f"T{n}", "key_points": ["a"]} for n in brief.policy.slides]
    plan = normalize_editorial_outline(stamp_outline_roles(raw, brief.policy))
    await plan_outline(_step(planner, brief=brief), _state("Mais curto", plan=plan))
    assert planner.requests[0].goal == "Siga a página"
    assert planner.requests[0].roles[0] == "hook"


@pytest.mark.parametrize(
    ("notes", "plan", "answered"),
    [
        # Scenario: Turning a plan down without a word plans a new one
        (("Antigo",), _plan(), 1),
        # Scenario: A plan that lost slides is planned again
        (("Faltam slides",), _plan()[:4], 0),
    ],
)
async def test_a_new_plan_is_made(
    monkeypatch: pytest.MonkeyPatch,
    notes: tuple[str, ...],
    plan: list[dict[str, object]],
    answered: int,
) -> None:
    made = AsyncMock(return_value=_plan("Outro"))
    monkeypatch.setattr(subject, "generate_outline", made)
    state = _state(*notes, plan=plan)
    state["round_answers"] = {PHASE_OUTLINE: {"outcome": "changed", "notes": answered}}
    updates = await plan_outline(_step(MagicMock()), state)
    assert updates == {"outline": _plan("Outro"), "outline_in_revision": []}


def test_a_refused_plan_is_kept_aside_only_with_a_new_wish() -> None:
    state = {"outline": _plan(), "phase_feedback": {PHASE_OUTLINE: ["Troque o 2"]}}
    refused = {"outline_approved": False}
    assert dropped_outline_updates(state, {"outline_approved": True}) == {}
    kept = dropped_outline_updates(state, refused)
    assert kept == {"outline": [], "outline_in_revision": _plan()}
    state["round_answers"] = {PHASE_OUTLINE: {"outcome": "changed", "notes": 1}}
    dropped = dropped_outline_updates(state, refused)
    assert dropped == {"outline": [], "outline_in_revision": []}


async def test_a_slide_of_the_plan_names_no_seller() -> None:
    seller = {"content": "Troca em 7 dias.", "source_type": "web_search"}
    given = EditorialWorkflowStartInput(
        topic="Troca",
        audience="a",
        brief="b",
        sources=[{**seller, "standing": "rival"}],
    )
    plan = _plan()
    plan[1]["citation"] = {"source_id": "S1", "label": "Loja Concorrente"}
    updates = await plan_outline(
        _step(_Planner(3), workflow_input=given), _state("Mude o slide 3", plan=plan)
    )
    assert updates["outline"][1]["citation"]["label"] == RIVAL_LABEL
