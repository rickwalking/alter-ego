"""The rules of a slide that is told again, compared part by part and in each language."""

from __future__ import annotations

from collections.abc import Mapping

from rag_backend.application.services.carousel.owner_autofix_paths import (
    text_at,
    visible_paths,
)
from rag_backend.application.services.carousel.spoken_texts import texts_of
from rag_backend.domain.constants.news_quotes import (
    LOCALE_EN,
    LOCALE_PT,
    PRESENTATION_EN_KEY,
    PRESENTATION_PT_KEY,
)
from rag_backend.domain.kept_facts import NO_CHANGES, FactChanges
from rag_backend.domain.kept_rules import changed_rules

_SLIDE = ""
_LANGUAGES = ((LOCALE_PT, PRESENTATION_PT_KEY), (LOCALE_EN, PRESENTATION_EN_KEY))


def _parts(payload: Mapping[str, object]) -> dict[str, str]:
    """The texts of the slide itself, and those of each of its items."""
    parts: dict[str, list[str]] = {_SLIDE: []}
    for path in visible_paths(payload):
        item, _, _ = path.rpartition(".")
        parts.setdefault(item, []).append(text_at(payload, path))
    return {item: "\n".join(filter(None, texts)) for item, texts in parts.items()}


def _changes(before: object, after: object, locale: str) -> FactChanges:
    old = _parts(before) if isinstance(before, Mapping) else {}
    new = _parts(after) if isinstance(after, Mapping) else {}
    items = tuple(dict.fromkeys((*old, *new)))
    return changed_rules(
        [old.get(item, "") for item in items],
        [new.get(item, "") for item in items],
        locale,
    )


def draft_rule_changes(
    draft: Mapping[str, object], said: Mapping[str, object]
) -> FactChanges:
    """The rules a try changed. A draft is Portuguese; its English comes from it later."""
    return _changes(texts_of(draft), texts_of(said), LOCALE_PT)


def record_rule_changes(
    before: Mapping[str, object], after: Mapping[str, object]
) -> FactChanges:
    """The rules a correction changed, in Portuguese and in English."""
    found = NO_CHANGES
    for locale, key in _LANGUAGES:
        found += _changes(before.get(key), after.get(key), locale)
    return found


__all__ = ["draft_rule_changes", "record_rule_changes"]
