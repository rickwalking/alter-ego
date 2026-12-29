"""Sanitization helpers for editorial workflow HTTP routes."""

from __future__ import annotations

from rag_backend.agents.input_sanitizer import sanitize_llm_input, sanitize_web_content
from rag_backend.api.schemas.carousel_workflow import (
    EditorialStructuredFeedback,
    LocalizedSlideReview,
)
from rag_backend.domain.constants.carousel_workflow import (
    FINAL_REVIEW_SEND_BACK_PHASES,
    STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY,
    STRUCTURED_FEEDBACK_PASTED_TEXTS_KEY,
    STRUCTURED_FEEDBACK_PICTURE_SLIDES_KEY,
    STRUCTURED_FEEDBACK_REMOVED_SOURCES_KEY,
    STRUCTURED_FEEDBACK_TARGET_PHASE_KEY,
)
from rag_backend.domain.constants.final_review_rounds import (
    STRUCTURED_FEEDBACK_APPROVAL_REASON_KEY,
)
from rag_backend.domain.copy_sanitize import sanitize_edited_copy
from rag_backend.domain.models.slide_look import LOOK_KEY, clean_look
from rag_backend.domain.text_sizes import TEXT_SIZES_KEY, clean_text_sizes


def _sanitize_payload_strings(value: object) -> object:
    """Sanitize every string in an edited-slide payload, recursively.

    Edited slide copy is final published content, so case is preserved (lowercasing
    corrupted headings and broke sentence-case validation) and the EN <strong> emphasis
    pair is kept.
    """
    if isinstance(value, str):
        return sanitize_edited_copy(value)
    if isinstance(value, list):
        return [_sanitize_payload_strings(item) for item in value]
    if isinstance(value, dict):
        return {
            str(key): _sanitize_payload_strings(item) for key, item in value.items()
        }
    return value


def sanitize_edited_slides(
    edited_slides: list[LocalizedSlideReview],
) -> list[dict[str, object]]:
    """Case-preservingly sanitize edited localized slide payloads.

    Shared by the review-step resume path and the completed-project
    slide-edit endpoint so both wires apply identical display-preserving
    sanitization (PT ``**`` + EN ``<strong>`` emphasis and case survive; other markup
    and injection patterns are stripped).

    Slide types are lowercase identifiers; the sanitizer no longer lowercases, so they
    are normalized explicitly.
    """
    sanitized: list[dict[str, object]] = []
    for slide in edited_slides:
        payload = slide.model_dump()
        edited: dict[str, object] = {
            "slide_index": payload["slide_index"],
            "slide_type": sanitize_llm_input(str(payload["slide_type"])).lower(),
            "presentation_pt": _sanitize_payload_strings(payload["presentation_pt"]),
            "presentation_en": _sanitize_payload_strings(payload["presentation_en"]),
        }
        if slide.text_sizes is not None:
            edited[TEXT_SIZES_KEY] = clean_text_sizes(slide.text_sizes) or {}
        if slide.look is not None:
            edited[LOOK_KEY] = clean_look(slide.look.model_dump()) or {}
        sanitized.append(edited)
    return sanitized


def sanitize_structured_feedback(
    feedback: EditorialStructuredFeedback | None,
) -> dict[str, object] | None:
    """Sanitize optional structured feedback from resume requests."""
    if feedback is None:
        return None
    raw = feedback.model_dump(exclude_none=True)
    sanitized: dict[str, object] = {}
    target = raw.get(STRUCTURED_FEEDBACK_TARGET_PHASE_KEY)
    if isinstance(target, str) and target in FINAL_REVIEW_SEND_BACK_PHASES:
        sanitized[STRUCTURED_FEEDBACK_TARGET_PHASE_KEY] = target
    edited = raw.get("edited_text")
    if isinstance(edited, str):
        safe_edited = sanitize_llm_input(edited)
        if safe_edited:
            sanitized["edited_text"] = safe_edited
    reason = sanitize_llm_input(feedback.approval_reason or "")
    if reason:
        sanitized[STRUCTURED_FEEDBACK_APPROVAL_REASON_KEY] = reason
    if feedback.edited_localized_slides:
        sanitized[STRUCTURED_FEEDBACK_EDITED_SLIDES_KEY] = sanitize_edited_slides(
            feedback.edited_localized_slides
        )
    if feedback.removed_sources:
        sanitized[STRUCTURED_FEEDBACK_REMOVED_SOURCES_KEY] = feedback.removed_sources
    pasted = [
        {"position": each.position, "text": text}
        for each in feedback.pasted_texts or []
        if (text := sanitize_web_content(each.text).strip())
    ]
    if pasted:
        sanitized[STRUCTURED_FEEDBACK_PASTED_TEXTS_KEY] = pasted
    if feedback.picture_slides:
        sanitized[STRUCTURED_FEEDBACK_PICTURE_SLIDES_KEY] = feedback.picture_slides
    return sanitized or None


__all__ = [
    "sanitize_edited_slides",
    "sanitize_structured_feedback",
]
