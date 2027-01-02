"""Schemas for carousel editorial workflow API."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from rag_backend.domain.constants.carousel_presentation import SEVERITY_BLOCKER
from rag_backend.domain.constants.carousel_workflow import SOURCE_TYPE_DOCUMENT
from rag_backend.domain.constants.final_review_rounds import APPROVAL_REASON_MAX_CHARS
from rag_backend.domain.models.slide_look import SlideLook
from rag_backend.domain.round_answer import RoundOutcome

ReviewAction = Literal["approve", "reject", "revise", "edit"]
REMOVED_SOURCES_MAX = 50
PICTURE_SLIDES_MAX = 50


class EditorialSourceInput(BaseModel):
    """Source material for editorial workflow."""

    title: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    source_type: str = SOURCE_TYPE_DOCUMENT


class EditorialWorkflowStartRequest(BaseModel):
    """Request body to start the 7-phase editorial workflow."""

    topic: str = Field(..., min_length=1)
    audience: str = Field(..., min_length=1)
    brief: str = Field(..., min_length=1)
    sources: list[EditorialSourceInput] = Field(default_factory=list)
    persona_id: str | None = None
    reviewer_id: str | None = None


class LocalizedSlideReview(BaseModel):
    """Bilingual slide copy exposed at content review.

    ``text_sizes`` is sent with an edit only: a size step per language and text. Without
    it the stored sizes stay; an empty one puts every text back to its own size.
    ``look`` works the same way.
    """

    slide_index: int
    slide_type: str
    presentation_pt: dict[str, object] = Field(default_factory=dict)
    presentation_en: dict[str, object] = Field(default_factory=dict)
    text_sizes: dict[str, dict[str, int]] | None = Field(
        default=None, exclude_if=lambda sizes: sizes is None
    )
    look: SlideLook | None = Field(default=None, exclude_if=lambda look: look is None)


class DrawnSlide(BaseModel):
    """What the template writes on a slide that its copy does not say."""

    slide_index: int
    sentence_pt: str = ""
    sentence_en: str = ""
    source: str = ""
    labels_pt: list[str] = Field(default_factory=list)
    labels_en: list[str] = Field(default_factory=list)


class EditorialStructuredFeedback(BaseModel):
    """Phase-specific structured feedback for workflow resume (CP-019).

    ``approval_reason`` is why a person approves a company's carousel below a minimum
    score; it counts at the final review only, after two failed rounds.
    ``removed_sources`` are the sources to take out at the research review,
    counted from 1. ``picture_slides`` are the slides whose picture is drawn again at
    the review of the pictures; the others keep theirs.
    """

    target_phase: str | None = None
    edited_text: str | None = None
    edited_localized_slides: list[LocalizedSlideReview] | None = None
    approval_reason: str | None = Field(
        default=None, max_length=APPROVAL_REASON_MAX_CHARS
    )
    removed_sources: list[Annotated[int, Field(ge=1)]] | None = Field(
        default=None, max_length=REMOVED_SOURCES_MAX
    )
    picture_slides: list[Annotated[int, Field(ge=1)]] | None = Field(
        default=None, max_length=PICTURE_SLIDES_MAX
    )


class EditorialWorkflowResumeRequest(BaseModel):
    """Human review response for workflow resume."""

    action: ReviewAction
    feedback: str | None = None
    expected_version: int = Field(..., ge=1)
    structured_feedback: EditorialStructuredFeedback | None = None


class EditorialWorkflowResumeAcceptedResponse(BaseModel):
    """Immediate acknowledgement for async workflow resume (RW-010)."""

    accepted: bool = True
    project_id: str
    current_phase: str
    phase_status: str
    lock_version: int


class SlideValidationViolationResponse(BaseModel):
    """One deterministic presentation validation violation.

    severity is "blocker" or "warning" and defaults to blocker, so a legacy report
    without the field keeps its blocking treatment client-side.
    """

    code: str
    message: str
    slide_index: int | None = None
    locale: str | None = None
    field: str | None = None
    severity: str = SEVERITY_BLOCKER


class SlideValidationReportResponse(BaseModel):
    """Aggregated presentation validation report for content review."""

    validation_status: str
    validated_at: str
    blocking: bool
    violations: list[SlideValidationViolationResponse] = Field(default_factory=list)


class FinalReviewResponse(BaseModel):
    """What the reviewer found on the finished carousel.

    ``points`` are for a person to look at and hold nothing. ``not_checked`` names the
    checks that could not run: without points it is only clean when this is empty.
    """

    points: list[SlideValidationViolationResponse] = Field(default_factory=list)
    not_checked: list[str] = Field(default_factory=list)


class SlideImagePrompt(BaseModel):
    """Image-generation prompt preview for one carousel slide."""

    slide_index: int
    title: str
    image_prompt: str
    rendered_image_prompt: str | None = None
    image_generation_key: str | None = None
    image_prompt_hash: str | None = None
    image_provider: str | None = None
    image_model: str | None = None
    image_style: str | None = None
    theme_name: str | None = None
    theme_colors: dict[str, str] | None = None


class PhaseFeedbackHistoryEntryResponse(BaseModel):
    """A consumed reviewer note, moved out of the active feedback once used.

    ``status`` is ``applied`` (a regeneration used it), ``dropped`` (a stale
    autopilot note) or ``migrated`` (a legacy note).
    """

    note: str
    source: str
    added_at: str
    status: str
    settled_at: str


class RoundAnswerResponse(BaseModel):
    """What the agent of a step did with the newest feedback.

    ``said`` is in the agent's own words and may be empty. ``slides`` changed,
    ``stayed`` were named in the feedback and did not, and ``unknown`` are named numbers
    that no slide has; ``added`` and ``removed`` count sources.
    """

    outcome: RoundOutcome
    said: str = ""
    slides: list[int] = Field(default_factory=list)
    stayed: list[int] = Field(default_factory=list)
    unknown: list[int] = Field(default_factory=list)
    added: int = 0
    removed: int = 0


class RunWorkResponse(BaseModel):
    """One thing being done in a run.

    ``done`` of ``total`` counts sources or slides, and ``dropped`` the sources that
    were not kept. ``slides`` names the slides the work is about.
    """

    act: str
    done: int | None = None
    total: int | None = None
    dropped: int | None = None
    site: str | None = None
    slides: list[int] = Field(default_factory=list)


class EditorialWorkflowStateResponse(BaseModel):
    """Current workflow state returned to clients.

    phase_feedback holds the active notes only; a content note leaves it once the
    regeneration used it and is then listed in phase_feedback_history.
    content_gate_validation is the fail-closed content-gate report, present only when
    the validate, repair and retry chain still ended blocking. design_recovery_hint is a
    client-displayable code set while the design step holds a blocking report (direct
    edits or a content send-back resolve it; a plain revise does not). The run_*
    metadata is populated only while phase_status is in_progress, so the create flow
    rebuilds the in-progress banner on reload without having seen the run.started event.
    """

    project_id: str
    current_phase: str
    phase_status: str
    research_findings: list[dict[str, object]] = Field(default_factory=list)
    outline: list[dict[str, object]] = Field(default_factory=list)
    slide_drafts: list[dict[str, object]] = Field(default_factory=list)
    image_assets: list[str] = Field(default_factory=list)
    design_applied: bool = False
    phase_progress: dict[str, object] | None = None
    status: str = "draft"
    lock_version: int = 1
    workflow_status: str = ""
    persona_scores: dict[str, object] = Field(default_factory=dict)
    caption: str | None = None
    blog_markdown: str | None = None
    linkedin_post_pt: str | None = None
    linkedin_post_en: str | None = None
    rubric_scores: dict[str, object] = Field(default_factory=dict)
    phase_feedback: dict[str, list[str]] = Field(default_factory=dict)
    phase_feedback_history: dict[str, list[PhaseFeedbackHistoryEntryResponse]] = Field(
        default_factory=dict
    )
    round_answers: dict[str, RoundAnswerResponse] = Field(
        default_factory=dict,
        exclude_if=lambda answers: not answers,
        description="Per step: what its agent did with the newest feedback.",
    )
    revision_count: dict[str, int] = Field(default_factory=dict)
    error_message: str | None = None
    slide_image_prompts: list[SlideImagePrompt] | None = None
    presentation_policy_version: str | None = None
    localized_slides: list[LocalizedSlideReview] = Field(default_factory=list)
    checklist_slide_indexes: list[int] = Field(
        default_factory=list,
        description=(
            "Slides whose structured items render as one checklist line each "
            "(the item title); the editor edits exactly that line."
        ),
    )
    drawn_slides: list[DrawnSlide] = Field(
        default_factory=list,
        exclude_if=lambda drawn: not drawn,
        description=(
            "What a company's slide draws besides its reviewed copy: the sentence of "
            "the last slide, the handwritten labels and the source in the footer. "
            "Empty on personal carousels."
        ),
    )
    takes_artwork: bool = Field(
        default=True,
        description=(
            "Whether any slide gets a generated image; false when the template "
            "draws every picture itself, so no image is ever stored."
        ),
    )
    presentation_validation: SlideValidationReportResponse | None = None
    content_gate_validation: SlideValidationReportResponse | None = None
    final_review: FinalReviewResponse | None = Field(
        default=None,
        description=(
            "The points the reviewer found and the checks that could not run. Only "
            "while the finished carousel waits for its approval."
        ),
    )
    design_recovery_hint: str | None = None
    run_started_at: datetime | None = None
    run_stage: str | None = None
    run_work: RunWorkResponse | None = Field(
        default=None,
        description=(
            "What is being done now, with only the facts that are known. Null when "
            "the step has told nothing yet."
        ),
    )
    run_phase: str | None = Field(
        default=None,
        description="The step the run makes; null when it is not known.",
    )
    waiting_ahead: int | None = Field(
        default=None,
        description=(
            "While the step waits for its turn: how many carousels run before it. "
            "Null once the step has started."
        ),
    )


__all__ = [
    "DrawnSlide",
    "EditorialSourceInput",
    "EditorialStructuredFeedback",
    "EditorialWorkflowResumeAcceptedResponse",
    "EditorialWorkflowResumeRequest",
    "EditorialWorkflowStartRequest",
    "EditorialWorkflowStateResponse",
    "FinalReviewResponse",
    "LocalizedSlideReview",
    "PhaseFeedbackHistoryEntryResponse",
    "ReviewAction",
    "RoundAnswerResponse",
    "RunWorkResponse",
    "SlideImagePrompt",
    "SlideValidationReportResponse",
    "SlideValidationViolationResponse",
]
