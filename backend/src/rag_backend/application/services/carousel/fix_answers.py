"""The texts in a model's answer to "rewrite these fields", by field id.

The model is asked for ``{"fixes": [{"id", "text"}]}``. It also answers with the bare
list, with one object, with the texts by id, with a few words first, or breaks off. Each
text is checked before it is used, so every complete one is worth reading.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping

from rag_backend.application.services.carousel.draft_blob_text import (
    parse_object_text,
    strip_code_fence,
)
from rag_backend.domain.constants.content_gate_repair import (
    GATE_REPAIR_JSON_FIXES_KEY,
    GATE_REPAIR_JSON_ID_KEY,
    GATE_REPAIR_JSON_TEXT_KEY,
)

NO_JSON = "no_json"
NO_FIXES = "no_fixes"
_STARTS = ("{", "[")


class UnreadableFixesError(TypeError):
    """The answer has no texts; the message says what is there instead."""


def _objects(answer: str) -> Iterator[object]:
    """Each JSON value of the answer, the whole one first.

    Of an answer that breaks off, these are the values inside it that are complete.
    """
    whole = parse_object_text(answer)
    if whole is not None:
        yield whole
        return
    text = strip_code_fence(answer)
    decoder = json.JSONDecoder()
    at = 0
    while at < len(text):
        if text[at] not in _STARTS:
            at += 1
            continue
        try:
            value, end = decoder.raw_decode(text, at)
        except ValueError:
            at += 1
            continue
        yield value
        at = end


def _listed(items: list[object]) -> dict[str, str]:
    fixes: dict[str, str] = {}
    for item in items:
        if not isinstance(item, Mapping):
            continue
        target_id = item.get(GATE_REPAIR_JSON_ID_KEY)
        text = item.get(GATE_REPAIR_JSON_TEXT_KEY)
        if isinstance(target_id, str) and isinstance(text, str):
            fixes[target_id] = text.strip()
    return fixes


def _fixes_in(value: object) -> dict[str, str] | None:
    """The texts of one JSON value; None when it has no place for them."""
    if isinstance(value, list):
        return _listed(value) or None
    if not isinstance(value, Mapping):
        return None
    given = value.get(GATE_REPAIR_JSON_FIXES_KEY)
    if isinstance(given, list):
        return _listed(given)
    if isinstance(given, Mapping):
        return {
            str(key): text.strip()
            for key, text in given.items()
            if isinstance(text, str)
        }
    return _listed([value]) or None


def parse_fixes(answer: str) -> dict[str, str]:
    """The texts of ``answer`` by field id; raises when it has none to read."""
    values = list(_objects(answer))
    found = [fixes for value in values if (fixes := _fixes_in(value)) is not None]
    if not found:
        raise UnreadableFixesError(NO_FIXES if values else NO_JSON)
    merged: dict[str, str] = {}
    for fixes in found:
        merged |= fixes
    return merged


__all__ = ["NO_FIXES", "NO_JSON", "UnreadableFixesError", "parse_fixes"]
