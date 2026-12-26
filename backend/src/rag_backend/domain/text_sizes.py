"""How much larger or smaller a person set each text of a slide.

A slide nobody resized has no such record, so its files and hashes stay as they were.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

TEXT_SIZES_KEY = "text_sizes"
MIN_SIZE_STEP, MAX_SIZE_STEP = -3, 3
_STEP_FACTOR = 1.08
_LANGUAGES = ("pt", "en")
_PATH = re.compile(r"^\w{1,40}(?:\[\d{1,2}\]\.\w{1,40})?$")


def size_factor(step: int) -> float:
    """How many times its own size a text is at ``step``."""
    return float(_STEP_FACTOR**step)


def _steps(raw: object) -> dict[str, int]:
    """The steps of one language that change something."""
    if not isinstance(raw, Mapping):
        return {}
    return {
        path: max(MIN_SIZE_STEP, min(MAX_SIZE_STEP, step))
        for path, step in raw.items()
        if isinstance(path, str)
        and _PATH.match(path)
        and isinstance(step, int)
        and not isinstance(step, bool)
        and step
    }


def clean_text_sizes(raw: object) -> dict[str, dict[str, int]] | None:
    """The steps by language and text, or None when every text has its own size."""
    if not isinstance(raw, Mapping):
        return None
    found = {language: _steps(raw.get(language)) for language in _LANGUAGES}
    return {language: steps for language, steps in found.items() if steps} or None


def with_text_sizes(
    record: dict[str, object], source: Mapping[str, object]
) -> dict[str, object]:
    """``record`` with the steps of ``source``, when it has any."""
    sizes = clean_text_sizes(source.get(TEXT_SIZES_KEY))
    return record if sizes is None else {**record, TEXT_SIZES_KEY: sizes}


__all__ = [
    "MAX_SIZE_STEP",
    "MIN_SIZE_STEP",
    "TEXT_SIZES_KEY",
    "clean_text_sizes",
    "size_factor",
    "with_text_sizes",
]
