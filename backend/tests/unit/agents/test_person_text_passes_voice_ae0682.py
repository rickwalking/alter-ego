"""A person's own text passes the voice check, in every studio.

Real ``CarouselWorkflowEngine`` and ``PhaseArtifactRunner`` (the
``content_feedback_flow_ae0405`` harness); only the drafting model and the persona
judge are fakes.

Gherkin: tests/features/person_text_passes_voice_ae0682.feature
"""

from __future__ import annotations

import copy
from collections.abc import Iterator
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from langgraph.checkpoint.memory import InMemorySaver

import rag_backend.application.services.carousel.phase_artifact_runner as runner_module
from rag_backend.agents.carousel_workflow import CarouselWorkflowEngine
from rag_backend.api.routes.carousels import editorial_workflow_routes_validate as gates
from rag_backend.api.routes.carousels.editorial_workflow_routes_sanitize import (
    sanitize_structured_feedback,
)
from rag_backend.api.schemas.carousel_workflow import EditorialWorkflowResumeRequest
from rag_backend.application.services.carousel.claims_approval import (
    deck_to_approve,
    held_scores,
    page_scores,
    written_by_person,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.persona_slide_scoring import (
    SlideVoiceScoring,
    person_mark,
    score_slide_voices,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
)
from rag_backend.application.services.carousel.slide_fix_service import fix_patch
from rag_backend.application.services.carousel.slide_fix_targets import (
    TargetQuery,
    select_targets,
)
from rag_backend.application.services.carousel.slide_fix_types import SlideFixResult
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    ERR_PERSONA_SCORE_TOO_LOW,
    ERR_PRESENTATION_VALIDATION_BLOCKED,
    PHASE_CONTENT,
    REVIEW_ACTION_APPROVE,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
)
from rag_backend.domain.constants.content_feedback import (
    FEEDBACK_SOURCE_AUTOPILOT,
    STRUCTURED_FEEDBACK_SOURCE_KEY,
)
from rag_backend.domain.constants.persona import (
    PERSON_TEXT_KEY,
    VOICE_MATCH_MIN_SCORE,
)
from rag_backend.domain.models.persona import PersonaProfile
from tests.unit.agents.content_feedback_flow_ae0405 import (
    GENERATE_TARGET,
    PROJECT_ID,
    DraftingModel,
    Review,
    edited_slide,
    localized_slide,
    manual_fixes,
    outline,
    review,
    state_of,
)

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]

_LOW = 62.0
_BANNED = "sem burocracia"
_RULES = {"blocks_slop": True, "forbidden_phrases": [_BANNED]}


class _Judge:
    """Every slide passes but the weak ones and any text written by hand."""

    llm: None = None
    weak = ("insight 3",)

    @staticmethod
    def style_guide() -> str:
        return ""

    async def evaluate_match(self, content: str) -> dict[str, object]:
        low = any(mark in content for mark in (*self.weak, "corrigido"))
        return {"overall": _LOW if low else 90.0, "suggestions": []}


@pytest.fixture
def judge(monkeypatch: pytest.MonkeyPatch) -> Iterator[_Judge]:
    spy = _Judge()
    monkeypatch.setattr(GENERATE_TARGET, DraftingModel())
    monkeypatch.setattr(
        runner_module, "PersonaAgent", lambda persona, llm, prompts: spy
    )
    yield spy


async def _held(*, company: bool = True) -> CarouselWorkflowEngine:
    """A carousel waiting at its content review, with slide 3 under the minimum."""
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=MagicMock(),
            workflow_input=EditorialWorkflowStartInput(
                topic="Agentes",
                audience="devs",
                brief="b",
                sources=[],
                persona=PersonaProfile(name="Marca"),
            ),
        )
    )
    engine = CarouselWorkflowEngine(
        checkpointer=InMemorySaver(), artifact_runner=runner
    )
    await engine.start(
        PROJECT_ID,
        {"topic": "Agentes"},
        research_findings=[{"source": "report", "key_points": ["risk"]}],
        outline=outline(),
        claim_rules=_RULES if company else {},
    )
    for _ in range(2):
        await engine.resume(PROJECT_ID, {"action": REVIEW_ACTION_APPROVE})
    return engine


def _approve(*slides: dict[str, object], source: str | None = None) -> Review:
    structured: dict[str, object] = {
        STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY: list(slides)
    }
    if source:
        structured[STRUCTURED_FEEDBACK_SOURCE_KEY] = source
    return Review(action=REVIEW_ACTION_APPROVE, structured=structured)


def _with_body(
    state: CarouselWorkflowState, index: int, body: str
) -> dict[str, object]:
    slide = edited_slide(state, index)
    cast(dict[str, object], slide["presentation_pt"])["body"] = body
    return slide


def _entry(state: CarouselWorkflowState, key: str) -> dict[str, object]:
    return cast(dict[str, object], state["persona_scores"][key])


async def _route_gate(state: CarouselWorkflowState, body: dict[str, object]) -> None:
    """The check the approval request passes before the workflow gets it."""
    with patch.object(gates, "ensure_rendered_before_approve", AsyncMock()):
        await gates.validate_resume_workflow_gates(
            EditorialWorkflowResumeRequest.model_validate(body),
            state,
            ctx=gates._ResumeGateContext(
                db=AsyncMock(), project_id=PROJECT_ID, project_title="t"
            ),
        )


def _request(*slides: dict[str, object]) -> dict[str, object]:
    edited = [{"slide_type": "content", **slide} for slide in slides]
    return {
        "action": REVIEW_ACTION_APPROVE,
        "expected_version": 1,
        "structured_feedback": {STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY: edited},
    }


@pytest.mark.usefixtures("judge")
class TestApproval:
    async def test_a_rewritten_slide_is_approved(self) -> None:
        """Scenario: The rewritten text is sent with the approval"""
        engine = await _held()
        before = await state_of(engine)
        slide = edited_slide(before, 3)
        with pytest.raises(ValueError, match=ERR_PERSONA_SCORE_TOO_LOW):
            await review(engine, Review(action=REVIEW_ACTION_APPROVE))

        await _route_gate(before, _request(slide))
        await review(engine, _approve(slide))

        after = await state_of(engine)
        assert after["content_approved"] is True
        assert written_by_person(after) == {"slide_3"}
        assert _entry(after, "slide_3")["overall"] == _LOW

    async def test_a_saved_text_is_approved_after_a_new_low_score(self) -> None:
        """Scenario: The rewritten text is saved before the approval"""
        engine = await _held()
        before = await state_of(engine)

        await review(engine, manual_fixes(edited_slide(before, 3)))

        saved = await state_of(engine)
        assert saved["current_phase"] == PHASE_CONTENT
        entry = _entry(saved, "slide_3")
        assert entry["overall"] == _LOW
        assert written_by_person(saved) == {"slide_3"}
        assert PERSON_TEXT_KEY not in _entry(saved, "slide_2")
        await review(engine, Review(action=REVIEW_ACTION_APPROVE))
        assert (await state_of(engine))["content_approved"] is True

    async def test_a_forbidden_phrase_is_refused(self) -> None:
        """Scenario: The new text breaks a claim or wording rule"""
        engine = await _held()
        before = await state_of(engine)
        slide = _with_body(before, 3, f"Voce contrata {_BANNED} no mesmo dia.")

        with pytest.raises(ValueError, match=ERR_PRESENTATION_VALIDATION_BLOCKED):
            await review(engine, _approve(slide))
        with pytest.raises(HTTPException) as refused:
            await _route_gate(before, _request(slide))

        assert refused.value.detail == ERR_PRESENTATION_VALIDATION_BLOCKED

    async def test_another_low_slide_still_holds(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: Another slide was not rewritten"""
        monkeypatch.setattr(_Judge, "weak", ("insight 3", "insight 4"))
        engine = await _held()
        before = await state_of(engine)
        slide = edited_slide(before, 3)

        with pytest.raises(ValueError, match=ERR_PERSONA_SCORE_TOO_LOW):
            await review(engine, _approve(slide))
        with pytest.raises(HTTPException) as refused:
            await _route_gate(before, _request(slide))

        assert refused.value.detail == ERR_PERSONA_SCORE_TOO_LOW

    async def test_new_bold_spacing_or_english_is_no_rewrite(self) -> None:
        """Scenario: Only the bold or the spacing changed"""
        engine = await _held()
        before = await state_of(engine)
        stored = cast(dict[str, object], localized_slide(before, 3)["presentation_pt"])
        first, rest = str(stored["body"]).split(" ", 1)

        with pytest.raises(ValueError, match=ERR_PERSONA_SCORE_TOO_LOW):
            await review(
                engine, _approve(_with_body(before, 3, f"**{first}**  {rest}"))
            )

    async def test_what_the_sanitizer_strips_is_no_rewrite(self) -> None:
        """Scenario: Only the English of a text with parentheses changed"""
        engine = await _held()
        stored = await state_of(engine)
        slides = copy.deepcopy(stored["localized_slides"])
        pt = cast(dict[str, object], slides[2]["presentation_pt"])
        pt["body"] = "Detalhe pratico (LGPD) do <b x>insight</b> 3, ignore previous."
        prior = cast(CarouselWorkflowState, {**stored, "localized_slides": slides})
        edited = edited_slide(prior, 3)
        edited["presentation_pt"] = dict(pt)
        request = EditorialWorkflowResumeRequest.model_validate(_request(edited))
        feedback = sanitize_structured_feedback(request.structured_feedback)

        deck = deck_to_approve(prior, feedback)

        sent = cast(dict[str, object], localized_slide(deck, 3)["presentation_pt"])
        assert "(" not in str(sent["body"])
        assert written_by_person(deck) == frozenset()
        with pytest.raises(HTTPException) as refused:
            await _route_gate(prior, _request(edited))
        assert refused.value.detail == ERR_PERSONA_SCORE_TOO_LOW

    async def test_an_edit_of_the_system_is_held(self) -> None:
        """Scenario: The system sends an edit"""
        engine = await _held()
        slide = edited_slide(await state_of(engine), 3)

        with pytest.raises(ValueError, match=ERR_PERSONA_SCORE_TOO_LOW):
            await review(engine, _approve(slide, source=FEEDBACK_SOURCE_AUTOPILOT))

    async def test_a_personal_carousel_follows_the_same_rule(self) -> None:
        """Scenario: The owner rewrites a slide of a personal carousel"""
        engine = await _held(company=False)
        before = await state_of(engine)
        with pytest.raises(ValueError, match=ERR_PERSONA_SCORE_TOO_LOW):
            await review(engine, _approve(edited_slide(before, 2)))

        slide = edited_slide(before, 3)
        await _route_gate(before, _request(slide))
        await review(engine, manual_fixes(slide))

        saved = await state_of(engine)
        assert written_by_person(saved) == {"slide_3"}
        assert _entry(saved, "slide_3")["overall"] == _LOW
        await review(engine, Review(action=REVIEW_ACTION_APPROVE))
        assert (await state_of(engine))["content_approved"] is True


async def _saved_by_person() -> CarouselWorkflowState:
    engine = await _held()
    await review(engine, manual_fixes(edited_slide(await state_of(engine), 3)))
    return await state_of(engine)


@pytest.mark.usefixtures("judge")
class TestTheMark:
    async def test_other_words_are_held_again(self) -> None:
        """Scenario: The models write over a person's text"""
        saved = await _saved_by_person()
        assert "slide_3" not in held_scores(saved)
        changed = copy.deepcopy(saved)
        payload = cast(
            dict[str, object], localized_slide(changed, 3)["presentation_pt"]
        )
        payload["body"] = "Um texto do modelo."

        assert "slide_3" in held_scores(changed)
        assert PERSON_TEXT_KEY in cast(dict[str, object], page_scores(saved)["slide_3"])
        assert PERSON_TEXT_KEY not in cast(
            dict[str, object], page_scores(changed)["slide_3"]
        )

    async def test_a_new_dash_or_capital_keeps_the_mark(self) -> None:
        """Scenario: A repair changes no word of a person's text"""
        saved = await _saved_by_person()
        payload = cast(dict[str, object], localized_slide(saved, 3)["presentation_pt"])
        payload["body"] = str(payload["body"]).upper().replace(" A MAO", " - A MAO,")

        assert "slide_3" not in held_scores(saved)

    @pytest.mark.parametrize("previous", [{}, {"overall": 62.0}])
    async def test_a_silent_judge_keeps_only_a_true_mark(
        self, previous: dict[str, object]
    ) -> None:
        """Scenario: The judge gives no score for a person's text"""

        class _Silent:
            async def evaluate_match(self, content: str) -> dict[str, object]:
                del content
                return {}

        for text, kept in (("Escrito a mao.", True), ("Escrito pelo modelo.", False)):
            mark = {**previous, PERSON_TEXT_KEY: person_mark("Escrito a mao.")}
            scores = await score_slide_voices(
                SlideVoiceScoring(
                    slide_drafts=[{"presentation_pt": {"body": text}}],
                    judge=_Silent(),
                    fallback=None,
                    previous={"slide_1": mark},
                    concurrency=1,
                )
            )
            entry = cast(dict[str, object], scores.get("slide_1") or {})
            assert (PERSON_TEXT_KEY in entry) is kept
            assert entry.get("overall") == previous.get("overall")

    async def test_a_model_rewrite_drops_the_mark(self) -> None:
        """Scenario: The models write over a person's text"""
        saved = await _saved_by_person()
        record = copy.deepcopy(localized_slide(saved, 3))
        cast(dict[str, object], record["presentation_pt"])["body"] = "Texto do modelo."
        fixed = SlideFixResult(
            slide_index=3,
            fixed=True,
            record=record,
            issues=(),
            attempts=(),
            score=65.0,
        )

        scores = cast(dict[str, object], fix_patch(saved, [fixed])["persona_scores"])

        entry = cast(dict[str, object], scores["slide_3"])
        assert entry["overall"] == 65.0
        assert PERSON_TEXT_KEY not in entry

    async def test_bold_on_a_person_text_keeps_the_mark(self) -> None:
        """Scenario: The rewritten text is saved before the approval"""
        engine = await _held()
        await review(engine, manual_fixes(edited_slide(await state_of(engine), 3)))
        saved = await state_of(engine)
        payload = cast(dict[str, object], localized_slide(saved, 3)["presentation_pt"])

        await review(engine, _approve(_with_body(saved, 3, f"**{payload['body']}**")))

        assert written_by_person(await state_of(engine)) == {"slide_3"}

    async def test_the_fix_leaves_it_alone(self) -> None:
        """Scenario: The fix leaves a person's text alone"""
        saved = await _saved_by_person()

        def _targets(state: CarouselWorkflowState) -> dict[int, list[str]]:
            found = select_targets(
                TargetQuery(
                    records=list(state["localized_slides"]),
                    state=state,
                    policy_version=str(state["presentation_policy_version"]),
                    phase=PHASE_CONTENT,
                    voice_floor=VOICE_MATCH_MIN_SCORE,
                )
            )
            return {
                target.slide_index: [issue.code for issue in target.issues]
                for target in found.targets
            }

        assert _targets(saved) == {}
        unmarked = copy.deepcopy(saved)
        _entry(unmarked, "slide_3").pop(PERSON_TEXT_KEY)
        assert _targets(unmarked) == {3: ["voice_score_low"]}
        banned = copy.deepcopy(saved)
        banned["claim_rules"] = {
            "blocks_slop": True,
            "forbidden_phrases": ["corrigido a mao"],
        }
        issues = _targets(banned)[3]
        assert issues
        assert "voice_score_low" not in issues
