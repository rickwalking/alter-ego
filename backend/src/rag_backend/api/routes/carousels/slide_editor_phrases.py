"""The owner's own banned phrases, named while they edit their slides."""

from __future__ import annotations

from collections.abc import Sequence

from rag_backend.api.routes.carousels.slide_editor_support import OpenEditor
from rag_backend.api.schemas.slide_editor import SlideIssueResponse
from rag_backend.modules.business_profile import is_tenant_carousel
from rag_backend.modules.editorial.public import PovInputsAcl
from rag_backend.modules.slide_editor.public import SlideWork, banned_in_own_words


async def phrase_warnings(
    editor: OpenEditor, slides: Sequence[SlideWork]
) -> list[SlideIssueResponse]:
    """What the voice of a personal carousel bans in new texts; none for a company."""
    project = editor.deck.project
    if is_tenant_carousel(project):
        return []
    persona = await PovInputsAcl(editor.db).project_persona(str(project.id))
    banned = persona.forbidden_phrases if persona else ()
    found = banned_in_own_words(editor.deck, slides, banned)
    return [SlideIssueResponse.of(issue) for issue in found]


__all__ = ["phrase_warnings"]
