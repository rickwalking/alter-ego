"""The notes a person or the autopilot left on a step, as the state holds them."""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_PHASE_FEEDBACK,
)


def phase_map(state: Mapping[str, object], field: str) -> dict[str, object]:
    raw = state.get(field)
    return dict(raw) if isinstance(raw, dict) else {}


def active_feedback_notes(state: Mapping[str, object], phase: str) -> list[str]:
    raw = phase_map(state, STATE_FIELD_PHASE_FEEDBACK).get(phase)
    if not isinstance(raw, list):
        return []
    return [str(note) for note in raw if str(note).strip()]


__all__ = ["active_feedback_notes", "phase_map"]
