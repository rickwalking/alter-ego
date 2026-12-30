"""A closing slide has one list of items: ``actions``, or ``features`` in its row.

Two places put them under ``features``: the drafting skill told the model to
return the closing checklist as ``features``, and the slide row stores a
closing slide's actions in its ``features`` column (there is no ``actions``
column). Every payload built for the workflow state goes through
``restore_closing_actions`` so the closing items keep one key end to end.

The English of a row starts from the translator's answer, which has ``actions``, and
then gets the ``features`` the slide draws. Rows kept both, so the points were
read twice and an older text came back. ``stored_closing`` leaves the drawn list only,
and ``closing_of_row`` reads the rows that still have both.
"""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.domain.constants.carousel import SLIDE_TYPE_CLOSING

_FEATURES = "features"
_ACTIONS = "actions"
_SLIDE_TYPE_KEYS = ("slide_type", "type")


def _is_closing(payload: Mapping[str, object], slide_type: str) -> bool:
    if slide_type:
        return slide_type == SLIDE_TYPE_CLOSING
    return any(payload.get(key) == SLIDE_TYPE_CLOSING for key in _SLIDE_TYPE_KEYS)


def _as_drawn(
    payload: Mapping[str, object], slide_type: str
) -> dict[str, object] | None:
    """The payload without the actions its features replace; None when not closing."""
    if not _is_closing(payload, slide_type):
        return None
    drawn = dict(payload)
    if drawn.get(_FEATURES):
        drawn.pop(_ACTIONS, None)
    return drawn


def stored_closing(
    translation: Mapping[str, object], slide_type: str
) -> dict[str, object]:
    """The English of a row as it is stored: one list, under ``features``."""
    stored = _as_drawn(translation, slide_type)
    if stored is None:
        return dict(translation)
    if actions := stored.pop(_ACTIONS, None):
        stored[_FEATURES] = actions
    return stored


def closing_of_row(payload: Mapping[str, object], slide_type: str) -> dict[str, object]:
    """The copy of a row with its one list under ``actions``: the one it draws."""
    drawn = _as_drawn(payload, slide_type)
    if drawn is None:
        return dict(payload)
    return restore_closing_actions(drawn, slide_type)


def restore_closing_actions(
    payload: dict[str, object], slide_type: str = ""
) -> dict[str, object]:
    """Move a closing payload's ``features`` under ``actions`` (in place).

    ``slide_type`` is the record's type when the payload carries none. Real actions
    always win, and the other list goes: a slide draws one.
    """
    if not _is_closing(payload, slide_type):
        return payload
    if payload.get(_ACTIONS):
        payload.pop(_FEATURES, None)
        return payload
    if not isinstance(payload.get(_FEATURES), list):
        return payload
    payload[_ACTIONS] = payload.pop(_FEATURES)
    return payload


__all__ = ["closing_of_row", "restore_closing_actions", "stored_closing"]
