"""Carousel workflow graph wiring and routing.

A phase whose artifacts failed leaves the graph (_ROUTE_FAILED routes to END) instead of
re-entering itself: content_phase_async returns early on a failed phase_status without
interrupting, so routing it back into the same node loops with no LLM call until the
LangGraph recursion limit.
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from rag_backend.agents.carousel_review_reopen import reopens_final_review
from rag_backend.agents.carousel_workflow_nodes import (
    approved_hold_phase,
    brief_phase,
    content_phase_async,
    design_phase_async,
    final_review_phase_async,
    images_phase_async,
    outline_phase_async,
    research_phase,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.carousel_workflow import (
    DESIGN_SEND_BACK_PHASES,
    FINAL_REVIEW_SEND_BACK_PHASES,
    IMAGES_SEND_BACK_PHASES,
    PHASE_APPROVED_HOLD,
    PHASE_BRIEF,
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_PUBLISHED,
    PHASE_RESEARCH,
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_FAILED,
    SEND_BACK_TARGET_PHASE_KEY,
)

_ROUTE_APPROVED = "approved"
_ROUTE_RETRY = "retry"
_ROUTE_DONE = "done"
_ROUTE_FAILED = "failed"

_PHASE_APPROVAL_FIELDS: dict[str, str] = {
    PHASE_RESEARCH: "research_approved",
    PHASE_OUTLINE: "outline_approved",
    PHASE_CONTENT: "content_approved",
    PHASE_DESIGN: "design_approved",
    PHASE_IMAGES: "images_approved",
    PHASE_FINAL_REVIEW: "quality_passed",
}


def undecided_gate_updates(phase: str) -> dict[str, object]:
    """What a write at a waiting ``phase`` needs so it does not decide its review.

    LangGraph routes after a write as if the phase had ended. The approval of an earlier
    round, or the target of an earlier send-back, would then move the carousel on.
    """
    approved_field = _PHASE_APPROVAL_FIELDS.get(phase)
    if approved_field is None:
        return {}
    return {approved_field: False, SEND_BACK_TARGET_PHASE_KEY: ""}


def _phase_failed(state: CarouselWorkflowState) -> bool:
    return str(state.get("phase_status", "")) == PHASE_STATUS_FAILED


def route_after_gate(state: CarouselWorkflowState, approved_field: str) -> str:
    if _phase_failed(state):
        return _ROUTE_FAILED
    if state.get(approved_field):
        return _ROUTE_APPROVED
    return _ROUTE_RETRY


def needs_gate_reopen(snapshot: object) -> bool:
    """Detect workflows stuck at END while still awaiting human review.

    A failed phase routes to END, so a retry must be able to re-enter it exactly like a
    review gate stuck at END; otherwise Command(resume) on a finished graph is a silent
    no-op.
    """
    next_nodes = getattr(snapshot, "next", ()) or ()
    if next_nodes:
        return False
    values = getattr(snapshot, "values", None)
    if not isinstance(values, dict):
        return False
    phase_status = str(values.get("phase_status", ""))
    if phase_status not in {PHASE_STATUS_AWAITING_HUMAN, PHASE_STATUS_FAILED}:
        return False
    phase = str(values.get("current_phase", ""))
    if not phase or phase == PHASE_PUBLISHED:
        return False
    approved_field = _PHASE_APPROVAL_FIELDS.get(phase)
    return not (approved_field and values.get(approved_field))


def route_after_design(state: CarouselWorkflowState) -> str:
    """Route the design gate.

    A design revise carrying ``target_phase=content`` re-enters the content
    node to regenerate the flagged copy; the design node clears the target on
    every non-send-back review, so a stale value from a prior cycle cannot
    re-route a plain revise.
    """
    if _phase_failed(state):
        return _ROUTE_FAILED
    if state.get("design_approved"):
        return _ROUTE_APPROVED
    target = state.get(SEND_BACK_TARGET_PHASE_KEY)
    if isinstance(target, str) and target in DESIGN_SEND_BACK_PHASES:
        return target
    return _ROUTE_RETRY


def route_after_images(state: CarouselWorkflowState) -> str:
    """Route the review of the pictures, which may send the texts back to the writer."""
    route = route_after_gate(state, "images_approved")
    target = state.get(SEND_BACK_TARGET_PHASE_KEY)
    if route != _ROUTE_RETRY or not isinstance(target, str):
        return route
    return target if target in IMAGES_SEND_BACK_PHASES else route


def route_after_final_review(state: CarouselWorkflowState) -> str:
    if state.get("quality_passed"):
        return _ROUTE_APPROVED
    target = state.get(SEND_BACK_TARGET_PHASE_KEY)
    if isinstance(target, str) and target in {
        PHASE_RESEARCH,
        PHASE_OUTLINE,
        PHASE_CONTENT,
        PHASE_DESIGN,
        PHASE_IMAGES,
    }:
        return target
    return _ROUTE_RETRY


def route_after_hold(state: CarouselWorkflowState) -> str:
    """Route a resumed approved-hold node.

    A send-back resume (revise + ``target_phase``) sets ``phase_status`` to
    ``awaiting_human`` plus a valid ``send_back_target_phase`` → return to that
    phase to regenerate it. Any other resume (an explicit approve/finalize) →
    END. The ``awaiting_human`` guard ignores a stale ``send_back_target_phase``
    from a prior cycle, so a finalize resume cannot re-trigger a send-back. A
    ``reopen_review`` resume (slide 1 changed after the approval) returns to the
    final review itself.

    In normal operation nothing resumes a held carousel with ``approve`` —
    publishing is a separate endpoint that never touches the graph — so a held
    carousel stays parked here and re-drivable; the END path is only the explicit
    finalize.
    """
    if reopens_final_review(state):
        return PHASE_FINAL_REVIEW
    if state.get("phase_status") == PHASE_STATUS_AWAITING_HUMAN:
        target = state.get(SEND_BACK_TARGET_PHASE_KEY)
        if isinstance(target, str) and target in FINAL_REVIEW_SEND_BACK_PHASES:
            return target
    return _ROUTE_DONE


def build_carousel_workflow_graph() -> StateGraph:
    """Build the 7-phase carousel workflow graph."""
    graph = StateGraph(CarouselWorkflowState)
    graph.add_node(PHASE_BRIEF, brief_phase)
    graph.add_node(PHASE_RESEARCH, research_phase)
    graph.add_node(PHASE_OUTLINE, outline_phase_async)
    graph.add_node(PHASE_CONTENT, content_phase_async)
    graph.add_node(PHASE_DESIGN, design_phase_async)
    graph.add_node(PHASE_IMAGES, images_phase_async)
    graph.add_node(PHASE_FINAL_REVIEW, final_review_phase_async)
    graph.add_node(PHASE_APPROVED_HOLD, approved_hold_phase)

    graph.set_entry_point(PHASE_BRIEF)
    graph.add_edge(PHASE_BRIEF, PHASE_RESEARCH)
    graph.add_conditional_edges(
        PHASE_RESEARCH,
        lambda state: route_after_gate(state, "research_approved"),
        {
            _ROUTE_APPROVED: PHASE_OUTLINE,
            _ROUTE_RETRY: PHASE_RESEARCH,
            _ROUTE_FAILED: END,
        },
    )
    graph.add_conditional_edges(
        PHASE_OUTLINE,
        lambda state: route_after_gate(state, "outline_approved"),
        {
            _ROUTE_APPROVED: PHASE_CONTENT,
            _ROUTE_RETRY: PHASE_OUTLINE,
            _ROUTE_FAILED: END,
        },
    )
    graph.add_conditional_edges(
        PHASE_CONTENT,
        lambda state: route_after_gate(state, "content_approved"),
        {
            _ROUTE_APPROVED: PHASE_DESIGN,
            _ROUTE_RETRY: PHASE_CONTENT,
            _ROUTE_FAILED: END,
        },
    )
    graph.add_conditional_edges(
        PHASE_DESIGN,
        route_after_design,
        {
            _ROUTE_APPROVED: PHASE_IMAGES,
            _ROUTE_RETRY: PHASE_DESIGN,
            _ROUTE_FAILED: END,
            PHASE_CONTENT: PHASE_CONTENT,
        },
    )
    graph.add_conditional_edges(
        PHASE_IMAGES,
        route_after_images,
        {
            _ROUTE_APPROVED: PHASE_FINAL_REVIEW,
            _ROUTE_RETRY: PHASE_IMAGES,
            _ROUTE_FAILED: END,
            PHASE_CONTENT: PHASE_CONTENT,
        },
    )
    graph.add_conditional_edges(
        PHASE_FINAL_REVIEW,
        route_after_final_review,
        {
            _ROUTE_APPROVED: PHASE_APPROVED_HOLD,
            _ROUTE_RETRY: PHASE_FINAL_REVIEW,
            PHASE_RESEARCH: PHASE_RESEARCH,
            PHASE_OUTLINE: PHASE_OUTLINE,
            PHASE_CONTENT: PHASE_CONTENT,
            PHASE_DESIGN: PHASE_DESIGN,
            PHASE_IMAGES: PHASE_IMAGES,
        },
    )
    graph.add_conditional_edges(
        PHASE_APPROVED_HOLD,
        route_after_hold,
        {
            _ROUTE_DONE: END,
            PHASE_FINAL_REVIEW: PHASE_FINAL_REVIEW,
            PHASE_RESEARCH: PHASE_RESEARCH,
            PHASE_OUTLINE: PHASE_OUTLINE,
            PHASE_CONTENT: PHASE_CONTENT,
            PHASE_DESIGN: PHASE_DESIGN,
            PHASE_IMAGES: PHASE_IMAGES,
        },
    )
    return graph


__all__ = [
    "build_carousel_workflow_graph",
    "needs_gate_reopen",
    "route_after_design",
    "route_after_images",
    "undecided_gate_updates",
]
