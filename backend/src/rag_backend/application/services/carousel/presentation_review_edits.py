"""Apply reviewer slide-copy edits to workflow state with re-validation."""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel.claims_gate import add_claims
from rag_backend.application.services.carousel.editorial_distribution_constants import (
    OUTLINE_LEGACY_BODY_KEY,
    OUTLINE_LEGACY_HEADING_KEY,
    SLIDE_DRAFT_TEXT_KEY,
    SLIDE_INDEX_KEY,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
    as_dict,
    resolve_slide_index,
)
from rag_backend.application.services.carousel.outline_normalize import (
    OUTLINE_FIELD_TITLE,
)
from rag_backend.application.services.carousel.owner_autofix_paths import ITEM_LISTS
from rag_backend.application.services.carousel.presentation_casing_markers import (
    drop_casing_repair_markers,
)
from rag_backend.application.services.carousel.presentation_review import (
    WORKFLOW_STATE_LOCALIZED_SLIDES_KEY,
    WORKFLOW_STATE_PRESENTATION_POLICY_VERSION_KEY,
    WORKFLOW_STATE_PRESENTATION_VALIDATION_KEY,
    WORKFLOW_STATE_TRANSLATIONS_EN_KEY,
    deserialize_translations_en,
    resolve_presentation_review_from_state,
    serialize_translations_en,
    validate_localized_slides,
    validation_report_to_dict,
)
from rag_backend.application.services.carousel.slide_parse_failures import (
    drop_parse_failure_marker,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_BLOCKING,
    STATE_FIELD_CONTENT_GATE_VALIDATION,
)
from rag_backend.domain.models.slide_look import STYLING_KEYS
from rag_backend.domain.slide_objects import VISUAL_KEY

_DRAWN_KEYS = (VISUAL_KEY, *STYLING_KEYS)
_LOCALE_BY_PAYLOAD_KEY: dict[str, str] = {
    PRESENTATION_PT_KEY: LANGUAGE_PT,
    PRESENTATION_EN_KEY: LANGUAGE_EN,
}


def merge_localized_slide_edits(
    current_slides: list[dict[str, object]],
    edited_slides: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Merge edited PT/EN payloads into current localized slides by slide index.

    A reviewer-provided payload supersedes the stored parse failure and the
    casing-repair markers for that locale. The text sizes of an edit replace the stored
    ones; an edit that names none keeps them.
    """
    edits_by_index: dict[int, dict[str, object]] = {}
    for edit in edited_slides:
        index = edit.get(SLIDE_INDEX_KEY)
        if isinstance(index, int):
            edits_by_index[index] = edit
    merged: list[dict[str, object]] = []
    for slide in current_slides:
        index = slide.get(SLIDE_INDEX_KEY)
        edit = edits_by_index.get(index) if isinstance(index, int) else None
        if edit is None:
            merged.append(dict(slide))
            continue
        updated = dict(slide)
        for locale_key in (PRESENTATION_PT_KEY, PRESENTATION_EN_KEY):
            payload = as_dict(edit.get(locale_key))
            if payload:
                updated[locale_key] = dict(payload)
                drop_parse_failure_marker(updated, _LOCALE_BY_PAYLOAD_KEY[locale_key])
                drop_casing_repair_markers(updated, _LOCALE_BY_PAYLOAD_KEY[locale_key])
        updated.update({key: edit[key] for key in _DRAWN_KEYS if key in edit})
        merged.append(updated)
    return merged


def _safe_str(value: object, default: str = "") -> str:
    """Return value as string if not None, else default."""
    if value is None:
        return default
    return str(value)


def _locale_heading_body(payload: Mapping[str, object] | None) -> tuple[str, str]:
    if payload is None:
        return "", ""
    heading = _safe_str(payload.get(OUTLINE_LEGACY_HEADING_KEY))
    body = _safe_str(payload.get(OUTLINE_LEGACY_BODY_KEY))
    return heading, body


def _apply_pt_edits(
    updated: dict[str, object],
    pt_payload: dict[str, object] | None,
) -> dict[str, object]:
    """Apply PT locale edits to the updated draft.

    The edited ``presentation_pt`` is the source of truth the slide
    rows are persisted from. It is always stored on the draft, the draft
    ``title`` follows its heading, and ``draft_text`` mirrors its body (even an
    empty one) so no stale raw copy can resurface at persist time.
    """
    if pt_payload is None:
        return updated
    heading = _safe_str(pt_payload.get(OUTLINE_LEGACY_HEADING_KEY))
    body = _safe_str(pt_payload.get(OUTLINE_LEGACY_BODY_KEY))
    if heading:
        updated[OUTLINE_FIELD_TITLE] = heading
        updated[OUTLINE_LEGACY_HEADING_KEY] = heading
    updated[SLIDE_DRAFT_TEXT_KEY] = body
    updated[OUTLINE_LEGACY_BODY_KEY] = body
    updated[PRESENTATION_PT_KEY] = dict(pt_payload)
    return updated


def _merge_one_draft(
    draft: dict[str, object],
    localized: dict[str, object],
) -> dict[str, object]:
    """Merge localized edits into a single draft (presentation copy wins)."""
    updated = dict(draft)
    pt_payload = as_dict(localized.get(PRESENTATION_PT_KEY))
    updated = _apply_pt_edits(updated, pt_payload)
    en_payload = as_dict(localized.get(PRESENTATION_EN_KEY))
    if en_payload is not None:
        updated[PRESENTATION_EN_KEY] = dict(en_payload)
    updated.update({key: localized[key] for key in _DRAWN_KEYS if key in localized})
    return updated


def _apply_edits_to_drafts(
    slide_drafts: list[dict[str, object]],
    merged_by_index: dict[int, dict[str, object]],
) -> list[dict[str, object]]:
    updated_drafts: list[dict[str, object]] = []
    for position, draft in enumerate(slide_drafts):
        if not isinstance(draft, dict):
            continue
        index = resolve_slide_index(draft, position + 1)
        localized = merged_by_index.get(index)
        if localized is None:
            updated_drafts.append(dict(draft))
            continue
        updated_drafts.append(_merge_one_draft(draft, localized))
    return updated_drafts


def _without_deleted_lists(
    translation: Mapping[str, object], english: Mapping[str, object]
) -> dict[str, object]:
    """The first translation without the lists a person took off the slide."""
    gone = {name for name in ITEM_LISTS if name not in english}
    return {key: value for key, value in translation.items() if key not in gone}


def _apply_edits_to_translations(
    state: Mapping[str, object],
    merged_by_index: dict[int, dict[str, object]],
) -> dict[str, object]:
    existing = (
        deserialize_translations_en(state.get(WORKFLOW_STATE_TRANSLATIONS_EN_KEY)) or {}
    )
    result: dict[int, dict[str, object]] = {
        index: dict(payload) for index, payload in existing.items()
    }
    for index, localized in merged_by_index.items():
        english = as_dict(localized.get(PRESENTATION_EN_KEY)) or {}
        heading, body = _locale_heading_body(english)
        if not heading and not body:
            continue
        entry = _without_deleted_lists(result.get(index) or {}, english)
        if heading:
            entry[OUTLINE_LEGACY_HEADING_KEY] = heading
        if body:
            entry[OUTLINE_LEGACY_BODY_KEY] = body
        result[index] = entry
    return serialize_translations_en(result)


def _validated_edit_updates(
    merged: list[dict[str, object]],
    policy_version: str | None,
) -> dict[str, object]:
    """Re-validate merged slides and build the base review updates.

    The fail-closed gate report is kept in sync with the edited slides, so a fixed slide
    clears the content-gate alert.
    """
    report = validate_localized_slides(merged, policy_version=policy_version)
    report_dict = validation_report_to_dict(report)
    return {
        WORKFLOW_STATE_LOCALIZED_SLIDES_KEY: merged,
        WORKFLOW_STATE_PRESENTATION_VALIDATION_KEY: report_dict,
        STATE_FIELD_CONTENT_GATE_VALIDATION: (
            dict(report_dict) if report_dict.get(STATE_FIELD_BLOCKING) is True else {}
        ),
    }


def apply_localized_slide_edits(
    state: Mapping[str, object],
    edited_slides: list[dict[str, object]],
) -> dict[str, object]:
    """Apply reviewer edits and return re-validated workflow state updates.

    Only the slides the reviewer actually edited are written back to the drafts and
    translations; untouched slides keep their draft fields.
    """
    review = resolve_presentation_review_from_state(state)
    current_raw = review.get(WORKFLOW_STATE_LOCALIZED_SLIDES_KEY)
    current = [slide for slide in (current_raw or []) if isinstance(slide, dict)]
    policy_version_raw = review.get(WORKFLOW_STATE_PRESENTATION_POLICY_VERSION_KEY)
    policy_version = str(policy_version_raw) if policy_version_raw else None
    merged = merge_localized_slide_edits(current, edited_slides)
    edited_indices = {
        edit.get(SLIDE_INDEX_KEY)
        for edit in edited_slides
        if isinstance(edit.get(SLIDE_INDEX_KEY), int)
    }
    merged_by_index: dict[int, dict[str, object]] = {}
    for slide in merged:
        index = slide.get(SLIDE_INDEX_KEY)
        if isinstance(index, int) and index in edited_indices:
            merged_by_index[index] = slide
    updates = _validated_edit_updates(merged, policy_version)
    if policy_version:
        updates[WORKFLOW_STATE_PRESENTATION_POLICY_VERSION_KEY] = policy_version
    add_claims(state, updates)
    slide_drafts = state.get("slide_drafts")
    if isinstance(slide_drafts, list) and slide_drafts:
        updates["slide_drafts"] = _apply_edits_to_drafts(slide_drafts, merged_by_index)
    translations = _apply_edits_to_translations(state, merged_by_index)
    if translations:
        updates[WORKFLOW_STATE_TRANSLATIONS_EN_KEY] = translations
    return updates


def edited_slides_block_approval(
    state: Mapping[str, object],
    edited_slides: list[dict[str, object]],
) -> bool:
    """Return True when edited slides still carry blocking violations."""
    updates = apply_localized_slide_edits(state, edited_slides)
    validation = updates.get(WORKFLOW_STATE_PRESENTATION_VALIDATION_KEY)
    if not isinstance(validation, dict):
        return False
    return validation.get("blocking") is True


__all__ = [
    "apply_localized_slide_edits",
    "edited_slides_block_approval",
    "merge_localized_slide_edits",
]
