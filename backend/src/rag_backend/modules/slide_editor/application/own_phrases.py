"""The banned phrases of a studio's own voice, in texts a person wrote.

A studio with claim rules is held by them. In one without, the person decides about
their own words, so a phrase is only named.
"""

from __future__ import annotations

from collections.abc import Sequence

from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_CLAIM_RULES
from rag_backend.domain.slop_copy import phrases_in
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.constants import CODE_BANNED_PHRASE
from rag_backend.modules.slide_editor.domain.models import SlideIssue, SlideWork

_MESSAGE = "On your list of banned phrases: {phrases}"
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


__all__ = ["banned_in_own_words"]
