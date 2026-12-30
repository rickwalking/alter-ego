"""Which texts an outline changed after they were written makes stale.

A finished carousel can go back to its outline. Its texts are kept, so only the slides
whose plan changed are written again; the others stay as the person left them.
"""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel.revision_scope import revision_scope
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_OUTLINE_CHANGED_SLIDES,
    STATE_FIELD_OUTLINE_IN_REVISION,
    STATE_FIELD_SLIDE_DRAFTS,
)


def replanned_slides(state: Mapping[str, object]) -> frozenset[int]:
    """The slides whose plan changed since their text was written."""
    raw = state.get(STATE_FIELD_OUTLINE_CHANGED_SLIDES)
    return (
        frozenset(each for each in raw if isinstance(each, int)) if raw else frozenset()
    )


def replanned_updates(
    state: Mapping[str, object], outline: object
) -> dict[str, object]:
    """Remember what differs in ``outline`` from the plan the texts were written from.

    Without a plan to compare with, every slide is a new one. The slides of an earlier
    round stay remembered until their texts are written.
    """
    if not state.get(STATE_FIELD_SLIDE_DRAFTS) or not isinstance(outline, list):
        return {}
    seen = state.get(STATE_FIELD_OUTLINE_IN_REVISION)
    before = seen if isinstance(seen, list) else []
    same = len(before) == len(outline)
    changed = {
        position
        for position, slide in enumerate(outline, 1)
        if not same or slide != before[position - 1]
    }
    return {
        STATE_FIELD_OUTLINE_CHANGED_SLIDES: sorted(changed | replanned_slides(state))
    }


def rewrite_scope(
    state: Mapping[str, object], notes: list[str]
) -> frozenset[int] | None:
    """The slides to write again for the notes and the changed plan; None for all."""
    replanned = replanned_slides(state)
    if not notes:
        return replanned or None
    asked = revision_scope(state, notes)
    return asked if asked is None else asked | replanned


__all__ = ["replanned_slides", "replanned_updates", "rewrite_scope"]
