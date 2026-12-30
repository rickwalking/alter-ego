"""Composition of the found covers (ADR-0043) for the worker and the webhook.

The parts are imported when they are used: the slide editor and the editorial facade
load the ORM, which itself registers the tables of this module.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.visual_templates import TEMPLATE_ETIQUETA
from rag_backend.modules.autopilot.domain.found_cover import CoverSubject, PhotoFound
from rag_backend.modules.business_profile import (
    deployed_profile,
    serves_personal_profile,
)

if TYPE_CHECKING:
    from rag_backend.modules.autopilot.application.found_covers import FoundCovers
    from rag_backend.modules.slide_editor.public import PhotoShelf


class _LazyFinder:
    """Builds the model only when a run really searches."""

    def __init__(self, shelf: PhotoShelf) -> None:
        self._shelf = shelf

    async def find(self, subject: CoverSubject) -> tuple[PhotoFound, ...]:
        from rag_backend.infrastructure.config.settings import get_settings
        from rag_backend.infrastructure.external.chat_model_factory import (
            build_role_models,
        )
        from rag_backend.modules.autopilot.application.cover_finder import CoverFinder
        from rag_backend.modules.autopilot.infrastructure.cover_eye import ModelCoverEye
        from rag_backend.modules.autopilot.infrastructure.cover_photos import (
            ShelfCoverPhotos,
        )

        eye = ModelCoverEye(build_role_models(get_settings()).fast)
        return await CoverFinder(ShelfCoverPhotos(self._shelf), eye).find(subject)


def _own_session() -> AsyncSession:
    from rag_backend.infrastructure.database.config import get_session_maker

    return get_session_maker()()


def found_covers(
    session: AsyncSession, sessions: Callable[[], AsyncSession] = _own_session
) -> FoundCovers:
    """The covers of one session's runs; what is found is kept on ``sessions``."""
    from rag_backend.infrastructure.config.settings import get_settings
    from rag_backend.modules.autopilot.application.found_covers import (
        FoundCoverDeps,
        FoundCovers,
    )
    from rag_backend.modules.autopilot.infrastructure.cover_offers import cover_offers
    from rag_backend.modules.autopilot.infrastructure.cover_studio import (
        EditorialCoverStudio,
        ProjectSlideOne,
    )
    from rag_backend.modules.autopilot.infrastructure.found_cover_store import (
        SqlFoundCovers,
    )
    from rag_backend.modules.autopilot.infrastructure.repository import (
        SqlAlchemyAutopilotRepository,
    )
    from rag_backend.modules.slide_editor.public import photo_shelf

    settings = get_settings()
    shelf = photo_shelf()
    for_company = not serves_personal_profile(settings)
    return FoundCovers(
        FoundCoverDeps(
            bot=cover_offers(session),
            topics=SqlAlchemyAutopilotRepository(session),
            store=SqlFoundCovers(sessions),
            finder=_LazyFinder(shelf),
            studio=EditorialCoverStudio(sessions, shelf, for_company=for_company),
            slide=ProjectSlideOne(session),
            owner_id=settings.autopilot_owner_user_id,
            for_company=for_company,
            enabled=deployed_profile().visual.template != TEMPLATE_ETIQUETA,
        )
    )


__all__ = ["found_covers"]
