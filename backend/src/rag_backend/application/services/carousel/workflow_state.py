"""Extended LangGraph state for the 7-phase carousel editorial workflow."""

from __future__ import annotations

from typing import TypedDict

from rag_backend.domain.constants.carousel_workflow import (
    PHASE_BRIEF,
    PHASE_STATUS_PENDING,
)


class CarouselWorkflowState(TypedDict, total=False):
    """State for human-in-the-loop carousel workflow.

    ``content_gate_validation`` is the fail-closed content-gate report (empty when the
    content build ended non-blocking; mirrored into the content interrupt payload).
    ``design_recovery_hint`` is set by the design ensure while the validation report
    still blocks ("" once it passes) and is mirrored into the design interrupt payload
    and the state response for the recovery UI. ``phase_feedback_notes`` holds tagged
    active notes, the consumed-note history and the parked-content marker; ``claim_rules`` is the
    profile's claim rule set, frozen at the start (absent: no claim check); ``final_review_rounds``
    is what the last scoring of the finished text said; ``outline_in_revision`` is the plan a
    person asked to change, until it is changed; ``round_answers`` is what each step's agent
    told about the newest feedback; ``decision_taken`` is only set on a
    state that was read, while the run of a decision has not left its gate; keys outside
    this schema are dropped by LangGraph.
    """

    project_id: str
    current_phase: str
    phase_status: str
    brief: dict[str, object]
    brief_approved: bool
    research_findings: list[dict[str, object]]
    research_notes: str
    research_approved: bool
    outline: list[dict[str, object]]
    outline_approved: bool
    slide_drafts: list[dict[str, object]]
    content_approved: bool
    design_applied: bool
    design_feedback: str
    design_approved: bool
    image_assets: list[str]
    images_approved: bool
    rubric_scores: dict[str, object]
    quality_passed: bool
    status: str
    phase_feedback: dict[str, list[str]]
    revision_count: dict[str, int]
    workflow_status: str
    assigned_reviewer_id: str
    caption: str
    blog_markdown: str
    blog_translations: dict[str, str]
    linkedin_post_pt: str
    linkedin_post_en: str
    phase_progress: dict[str, object]
    persona_scores: dict[str, object]
    send_back_target_phase: str
    workflow_error: str
    presentation_policy_version: str
    localized_slides: list[dict[str, object]]
    presentation_validation: dict[str, object]
    content_gate_validation: dict[str, object]
    design_recovery_hint: str
    translations_en: dict[str, object]
    phase_feedback_notes: dict[str, list[dict[str, str]]]
    phase_feedback_history: dict[str, list[dict[str, str]]]
    content_artifacts_parked: bool
    claim_rules: dict[str, object]
    final_review_rounds: dict[str, object]
    outline_in_revision: list[dict[str, object]]
    outline_changed_slides: list[int]
    round_answers: dict[str, dict[str, object]]
    decision_taken: bool


def get_initial_carousel_state(
    project_id: str,
    brief: dict[str, object] | None = None,
) -> CarouselWorkflowState:
    """Build the initial workflow state for a carousel project."""
    return {
        "project_id": project_id,
        "current_phase": PHASE_BRIEF,
        "phase_status": PHASE_STATUS_PENDING,
        "brief": brief or {},
        "brief_approved": False,
        "research_findings": [],
        "research_notes": "",
        "research_approved": False,
        "outline": [],
        "outline_approved": False,
        "slide_drafts": [],
        "content_approved": False,
        "design_applied": False,
        "design_feedback": "",
        "design_approved": False,
        "image_assets": [],
        "images_approved": False,
        "rubric_scores": {},
        "quality_passed": False,
        "status": "draft",
        "phase_feedback": {},
        "revision_count": {},
        "workflow_status": "",
        "caption": "",
        "blog_markdown": "",
        "blog_translations": {},
        "linkedin_post_pt": "",
        "linkedin_post_en": "",
        "phase_progress": {},
        "persona_scores": {},
    }


__all__ = ["CarouselWorkflowState", "get_initial_carousel_state"]
