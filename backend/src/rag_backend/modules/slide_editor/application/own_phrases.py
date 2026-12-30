"""The phrases of a studio's own voice: the banned ones, and those not translated.

A studio with claim rules is held by them. In one without, the person decides about
their own words, so a phrase is only named. A Portuguese phrase of the voice left in
the English text is named wherever it came from.
"""

from __future__ import annotations

from collections.abc import Sequence

from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.constants.carousel_presentation import (
    VIOLATION_PHRASE_NOT_TRANSLATED,
)
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_CLAIM_RULES
from rag_backend.domain.slop_copy import phrases_in
from rag_backend.domain.voice_phrases import left_phrases
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.constants import CODE_BANNED_PHRASE
from rag_backend.modules.slide_editor.domain.models import SlideIssue, SlideWork

_MESSAGE = "On your list of banned phrases: {phrases}"
_LEFT = "Left in Portuguese: {phrases}"
_BETWEEN = "; "


def banned_in_own_words(
    deck: EditorDeck, slides: Sequence[SlideWork], banned: Sequence[str]
) -> tuple[SlideIssue, ...]:
    """A warning for each text of ``slides`` that is new and has a ``banned`` phrase.

    A text the carousel already had is not named, wherever it stands on its slide now.
    """
    if deck.source.state.get(STATE_FIELD_CLAIM_RULES):
        return ()
    before = {
        (slide.index, language): set(texts.values())
        for slide in deck.current.slides
        for language, texts in slide.texts.items()
    }
    return tuple(
        SlideIssue(
            code=CODE_BANNED_PHRASE,
            message=_MESSAGE.format(phrases=_BETWEEN.join(dict.fromkeys(found))),
            slide_index=slide.index,
            locale=language,
            field=path,
            blocking=False,
        )
        for slide in slides
        for language in deck.languages
        for path, text in slide.texts.get(language, {}).items()
        if text not in before.get((slide.index, language), ())
        and (found := phrases_in(text, banned))
    )


def left_in_english(
    slides: Sequence[SlideWork], phrases: Sequence[str]
) -> tuple[SlideIssue, ...]:
    """A warning for each English text of ``slides`` that keeps one of ``phrases``."""
    return tuple(
        SlideIssue(
            code=VIOLATION_PHRASE_NOT_TRANSLATED,
            message=_LEFT.format(phrases=_BETWEEN.join(found)),
            slide_index=slide.index,
            locale=LANGUAGE_EN,
            field=path,
            blocking=False,
        )
        for slide in slides
        for path, english in slide.texts.get(LANGUAGE_EN, {}).items()
        if (
            found := left_phrases(
                slide.texts.get(LANGUAGE_PT, {}).get(path, ""), english, phrases
            )
        )
    )


__all__ = ["banned_in_own_words", "left_in_english"]
