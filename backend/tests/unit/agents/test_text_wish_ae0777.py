"""A person's note on the texts changes only what it is about.

Gherkin: tests/features/text_changes_ae0777.feature

Real engine and real artifact runner; the drafting model and the writer who changes
texts are fakes.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import cast
from unittest.mock import MagicMock

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
from rag_backend.application.services.carousel.content_feedback_lifecycle import (
    feedback_history,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_CONTENT,
    REVIEW_ACTION_REVISE,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.domain.constants.content_feedback import (
    FEEDBACK_SOURCE_AUTOPILOT,
    STRUCTURED_FEEDBACK_SOURCE_KEY,
)
from rag_backend.domain.models.source_page import SourcePage
from rag_backend.domain.models.text_revision import (
    SlideText,
    TextRevision,
    TextRevisionRequest,
)
from rag_backend.domain.round_answer import RoundOutcome, answer_at
from rag_backend.domain.run_work import WORK_CHANGING, RunWork
from tests.unit.agents.content_feedback_flow_ae0405 import (
    GENERATE_TARGET,
    DraftingModel,
    Review,
    edited_slide,
    localized_slide,
    park_at_content,
    review,
    state_of,
)

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]

_WORK_TARGET = "rag_backend.application.services.carousel.text_wish.tell_work"
_PAGES_TARGET = "rag_backend.application.services.carousel.text_wish.known_pages"
_NEW = {"pt": "Qual frase você guardaria?", "en": "Which line would you keep?"}
_ALL = range(1, 8)


@dataclass
class _Writer:
    """Answers with the bodies of ``slides``; keeps what it was asked."""

    slides: tuple[int, ...] = ()
    said: str = "Troquei a pergunta."
    refused: bool = False
    anew: bool = False
    asked: list[TextRevisionRequest] = field(default_factory=list)

    async def revise_texts(self, request: TextRevisionRequest) -> TextRevision:
        self.asked.append(request)
        changes = tuple(
            SlideText(index, language, "body", text)
            for index in self.slides
            if index in request.open_slides
            for language, text in _NEW.items()
        )
        return TextRevision(changes, self.said, self.refused, self.anew)


@pytest.fixture
def drafter(monkeypatch: pytest.MonkeyPatch) -> Iterator[DraftingModel]:
    model = DraftingModel()
    monkeypatch.setattr(GENERATE_TARGET, model)
    yield model


@pytest.fixture
def told(monkeypatch: pytest.MonkeyPatch) -> list[RunWork]:
    work: list[RunWork] = []

    async def tell(each: RunWork) -> None:
        work.append(each)

    monkeypatch.setattr(_WORK_TARGET, tell)
    return work


async def _parked(drafter: DraftingModel, writer: _Writer) -> CarouselWorkflowEngine:
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=MagicMock(),
            workflow_input=EditorialWorkflowStartInput(
                topic="Agentes", audience="devs", brief="b", sources=[]
            ),
            slide_draft_retry=drafter.retry,
            text_reviser=writer,
        )
    )
    engine = CarouselWorkflowEngine(
        checkpointer=InMemorySaver(), artifact_runner=runner
    )
    await park_at_content(engine)
    return engine


def _wish(note: str, structured: dict[str, object] | None = None) -> Review:
    return Review(REVIEW_ACTION_REVISE, note, structured)


def _copy(state: CarouselWorkflowState, index: int) -> dict[str, object]:
    return dict(localized_slide(state, index))


def _bodies(state: CarouselWorkflowState, index: int) -> list[object]:
    slide = localized_slide(state, index)
    return [
        cast(dict[str, object], slide[key])["body"]
        for key in ("presentation_pt", "presentation_en")
    ]


def _outcome(state: CarouselWorkflowState) -> object:
    return answer_at(state, PHASE_CONTENT).get("outcome")


async def test_only_the_asked_text_changes(
    drafter: DraftingModel, told: list[RunWork]
) -> None:
    """Scenario: Only the asked text changes"""
    writer = _Writer(slides=(7,))
    engine = await _parked(drafter, writer)
    before, drafted = await state_of(engine), len(drafter.calls)

    await review(engine, _wish("Quero uma pergunta nova no slide 7"))

    state = await state_of(engine)
    assert len(drafter.calls) == drafted
    assert _bodies(state, 7) == list(_NEW.values())
    for index in range(1, 7):
        assert _copy(state, index) == _copy(before, index)
    assert state["slide_drafts"][:6] == before["slide_drafts"][:6]
    assert state["slide_drafts"][6]["draft_text"] == _NEW["pt"]
    answer = answer_at(state, PHASE_CONTENT)
    assert answer["outcome"] == RoundOutcome.CHANGED
    assert (answer["said"], list(answer["slides"])) == (writer.said, [7])
    assert told == [RunWork(WORK_CHANGING, slides=(7,))]
    assert writer.asked[0].facts == "- risk"
    (entry,) = feedback_history(state, PHASE_CONTENT)
    assert entry["status"] == "applied"


async def test_a_change_on_another_slide_is_left_out(drafter: DraftingModel) -> None:
    """Scenario: Another slide than the named one stays"""
    writer = _Writer(slides=(2, 3))
    engine = await _parked(drafter, writer)
    before = await state_of(engine)
    await review(engine, _wish("Muda o texto do slide 2"))
    state = await state_of(engine)
    assert writer.asked[0].open_slides == {2}
    assert _bodies(state, 2) == list(_NEW.values())
    assert _copy(state, 3) == _copy(before, 3)


async def test_a_slide_left_alone_stays(drafter: DraftingModel) -> None:
    """Scenario: A slide the person wants left alone stays"""
    writer = _Writer(slides=(2, 3))
    engine = await _parked(drafter, writer)
    before = await state_of(engine)
    await review(engine, _wish("Deixe mais direto, mas não mexa no slide 3"))
    state = await state_of(engine)
    assert writer.asked[0].open_slides == set(_ALL) - {3}
    assert _bodies(state, 2) == list(_NEW.values())
    assert _copy(state, 3) == _copy(before, 3)


@pytest.mark.parametrize(
    ("refused", "outcome"),
    [(True, RoundOutcome.UNCHANGED), (False, RoundOutcome.QUESTION)],
)
async def test_words_without_a_change(
    drafter: DraftingModel, told: list[RunWork], *, refused: bool, outcome: RoundOutcome
) -> None:
    """Scenario: A wish the writer cannot meet is answered

    Scenario: A question back changes nothing
    """
    engine = await _parked(drafter, _Writer(said="Conte um caso.", refused=refused))
    before, drafted = await state_of(engine), len(drafter.calls)
    await review(engine, _wish("Conte algo pessoal meu"))
    state = await state_of(engine)
    assert len(drafter.calls) == drafted
    assert state["localized_slides"] == before["localized_slides"]
    assert state["slide_drafts"] == before["slide_drafts"]
    assert _outcome(state) == outcome
    assert answer_at(state, PHASE_CONTENT)["said"] == "Conte um caso."
    assert told == [RunWork(WORK_CHANGING, slides=())]


async def test_nothing_changed_and_nothing_said(drafter: DraftingModel) -> None:
    engine = await _parked(drafter, _Writer(said=""))
    await review(engine, _wish("Tanto faz"))
    assert _outcome(await state_of(engine)) == RoundOutcome.UNCHANGED


async def test_named_slides_that_stayed_are_told(drafter: DraftingModel) -> None:
    """Scenario: A named slide that did not change is told"""
    writer = _Writer(slides=(2,))
    engine = await _parked(drafter, writer)
    await review(engine, _wish("Corrija os slides 2, 4 e 5. Não mexa no slide 3."))
    answer = answer_at(await state_of(engine), PHASE_CONTENT)
    assert writer.asked[0].named == {2, 4, 5}
    assert list(answer["slides"]) == [2]
    assert list(answer["stayed"]) == [4, 5]
    assert answer["outcome"] == RoundOutcome.PARTLY


async def test_a_slide_that_does_not_exist_is_told(drafter: DraftingModel) -> None:
    """Scenario: A number that no slide has is told

    Scenario: A slide to be left as it is counts as no failure
    """
    writer = _Writer(slides=(4,), said="")
    engine = await _parked(drafter, writer)
    wish = "Slide 99: apague. Slide 2: deixe como está. Slide 4: mais curto."
    await review(engine, _wish(wish))
    answer = answer_at(await state_of(engine), PHASE_CONTENT)
    assert (writer.asked[0].named, writer.asked[0].unknown) == ({4}, (99,))
    assert [list(answer[key]) for key in ("slides", "stayed", "unknown")] == [
        [4],
        [],
        [99],
    ]
    assert answer["outcome"] == RoundOutcome.PARTLY


async def test_it_is_told_when_nothing_changed(drafter: DraftingModel) -> None:
    """Scenario: A number that no slide has is told"""
    engine = await _parked(drafter, _Writer(said=""))
    await review(engine, _wish("Slide 99: apague"))
    answer = answer_at(await state_of(engine), PHASE_CONTENT)
    assert list(answer["unknown"]) == [99]
    assert answer["outcome"] == RoundOutcome.UNCHANGED


async def test_a_part_that_was_not_done(drafter: DraftingModel) -> None:
    """Scenario: A part that was not done is told"""
    engine = await _parked(drafter, _Writer(slides=(2,), refused=True))
    await review(engine, _wish("Muda o slide 2 e conte minha infância"))
    assert _outcome(await state_of(engine)) == RoundOutcome.PARTLY


async def test_all_texts_again_when_asked_for(drafter: DraftingModel) -> None:
    """Scenario: All texts are written again only when asked for"""
    writer = _Writer(slides=(2,))
    engine = await _parked(drafter, writer)
    await review(engine, _wish("Muda o slide 2"))
    drafted = len(drafter.calls)
    assert _outcome(await state_of(engine))

    writer.slides, writer.anew = (), True
    await review(engine, _wish("Escreva todos os textos de novo, outro ângulo"))

    state = await state_of(engine)
    assert len(drafter.calls) == drafted + 1
    assert not answer_at(state, PHASE_CONTENT)
    assert _bodies(state, 2) != list(_NEW.values())


async def test_hand_edits_come_before_the_wish(drafter: DraftingModel) -> None:
    """Scenario: Changes made by hand are taken along"""
    writer = _Writer(slides=(7,))
    engine = await _parked(drafter, writer)
    edit = edited_slide(await state_of(engine), 2)
    edits: dict[str, object] = {STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY: [edit]}
    await review(engine, _wish("Pergunta nova no slide 7", edits))
    state = await state_of(engine)
    own = cast(dict[str, object], edit["presentation_pt"])["body"]
    seen = {each.place: each.text for each in writer.asked[0].texts}
    assert seen[2, "pt", "body"] == own
    assert _bodies(state, 2)[0] == own
    assert _bodies(state, 7) == list(_NEW.values())


async def test_the_autopilots_note_is_no_wish(drafter: DraftingModel) -> None:
    writer = _Writer(slides=(2,))
    engine = await _parked(drafter, writer)
    source: dict[str, object] = {
        STRUCTURED_FEEDBACK_SOURCE_KEY: FEEDBACK_SOURCE_AUTOPILOT
    }
    await review(engine, _wish("slide 2 (pt body): too long", source))
    assert writer.asked == []


async def test_the_writer_reads_the_pages(
    drafter: DraftingModel, told: list[RunWork], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scenario: A detail that only a page has is read"""
    pages = (SourcePage(1, "Uma página."),)
    monkeypatch.setattr(_PAGES_TARGET, lambda _state: pages)
    writer = _Writer(slides=(7,))
    engine = await _parked(drafter, writer)

    await review(engine, _wish("Quero uma pergunta nova no slide 7"))

    assert writer.asked[0].pages == pages
