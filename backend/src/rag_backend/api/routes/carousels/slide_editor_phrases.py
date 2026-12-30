"""The phrases of the owner's own voice, named while they edit their slides."""

from __future__ import annotations

from collections.abc import Sequence

from rag_backend.api.routes.carousels.slide_editor_support import OpenEditor
from rag_backend.api.schemas.slide_editor import SlideIssueResponse
from rag_backend.modules.business_profile import carousel_profile, is_tenant_carousel
from rag_backend.modules.editorial.public import PovInputsAcl
from rag_backend.modules.slide_editor.public import (
    SlideIssue,
    SlideWork,
    banned_in_own_words,
    left_in_english,
)


async def phrase_warnings(
    editor: OpenEditor, slides: Sequence[SlideWork]
) -> list[SlideIssueResponse]:
    """Phrases of the voice left in Portuguese, and the banned ones in new texts.

    A company's banned phrases are held by its own rules, so they are not named here.
    """
    return [SlideIssueResponse.of(issue) for issue in await _found(editor, slides)]


async def _found(
    editor: OpenEditor, slides: Sequence[SlideWork]
) -> tuple[SlideIssue, ...]:
    project = editor.deck.project
    if is_tenant_carousel(project):
        voice = carousel_profile(project).persona
        return left_in_english(slides, voice.preferred_phrases) if voice else ()
    persona = await PovInputsAcl(editor.db).project_persona(str(project.id))
    if persona is None:
        return ()
    return (
        *banned_in_own_words(editor.deck, slides, persona.forbidden_phrases),
        *left_in_english(slides, persona.preferred_phrases),
    )


__all__ = ["phrase_warnings"]
