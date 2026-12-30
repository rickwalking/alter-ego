"""Composition root of the slide editor module."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from datetime import UTC, datetime
from functools import lru_cache, partial

import structlog
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel_template.families.registry import (
    drawn_template,
)
from rag_backend.domain.models.slide_look import SlideLook
from rag_backend.domain.protocols import ExportConfig
from rag_backend.modules.slide_editor.application.deck import EditorDeck
from rag_backend.modules.slide_editor.application.drafts import SlideDrafts
from rag_backend.modules.slide_editor.application.drawing import drawing_file
from rag_backend.modules.slide_editor.application.photo_shelf import (
    PhotoMemory,
    PhotoShelf,
)
from rag_backend.modules.slide_editor.application.photos import PhotoLibrary
from rag_backend.modules.slide_editor.application.picture_requests import (
    PictureLog,
    PictureRun,
    SlidePictures,
)
from rag_backend.modules.slide_editor.constants import (
    CODE_TEXT_IN_THE_WAY,
    CODE_TEXT_UNREADABLE,
)
from rag_backend.modules.slide_editor.domain.photo import PhotoSource
from rag_backend.modules.slide_editor.infrastructure.cleveland_photos import (
    ClevelandPhotos,
)
from rag_backend.modules.slide_editor.infrastructure.commons_photos import (
    CommonsPhotos,
)
from rag_backend.modules.slide_editor.infrastructure.draft_rows import SqlDraftRows
from rag_backend.modules.slide_editor.infrastructure.english_words import EnglishWords
from rag_backend.modules.slide_editor.infrastructure.nasa_photos import NasaPhotos
from rag_backend.modules.slide_editor.infrastructure.openverse_photos import (
    OpenversePass,
    OpenversePhotos,
)
from rag_backend.modules.slide_editor.infrastructure.picture_rows import (
    SqlPictureLog,
    SqlPictureRows,
)
from rag_backend.modules.slide_editor.infrastructure.stock_photos import (
    PexelsPhotos,
    PixabayPhotos,
)

logger = structlog.get_logger(__name__)

_LOG_LOST = "slide_picture_run_lost"
_drawing: set[asyncio.Task[None]] = set()


def _now() -> datetime:
    return datetime.now(UTC)


def slide_drafts(session: AsyncSession, deck: EditorDeck) -> SlideDrafts:
    """The draft of the deck's carousel."""
    rows = SqlDraftRows(session, str(deck.project.id), _now)
    return SlideDrafts(rows, deck.current, _now)


def slide_pictures(session: AsyncSession, project_id: str) -> SlidePictures:
    """The pictures people asked for on the slides of one carousel."""
    return SlidePictures(SqlPictureRows(session, project_id, _now), _now)


def picture_log() -> PictureLog:
    """What a run writes down, on sessions of its own."""
    from rag_backend.infrastructure.database.config import get_session_maker

    return SqlPictureLog(get_session_maker(), _now)


@lru_cache
def _photo_memory() -> PhotoMemory:
    return PhotoMemory()


@lru_cache
def _openverse_pass(client_id: str, secret: str) -> OpenversePass:
    return OpenversePass(client_id, SecretStr(secret))


def photo_shelf() -> PhotoShelf:
    """The libraries of photos; those that need a key are only there with one.

    Wikimedia asks who calls, so it learns the address of this installation. The others
    learn the name of the program only.
    """
    from rag_backend.infrastructure.config.settings import get_settings

    settings = get_settings()
    contact = settings.carousel_public_base_url
    known = _openverse_pass(
        settings.openverse_client_id,
        settings.openverse_client_secret.get_secret_value(),
    )
    libraries: dict[PhotoSource, PhotoLibrary] = {
        PhotoSource.COMMONS: CommonsPhotos(contact),
        PhotoSource.OPENVERSE: OpenversePhotos(known),
        PhotoSource.NASA: NasaPhotos(),
        PhotoSource.CLEVELAND: ClevelandPhotos(),
    }
    if settings.pexels_api_key.get_secret_value():
        libraries[PhotoSource.PEXELS] = PexelsPhotos(settings.pexels_api_key)
    if settings.pixabay_api_key.get_secret_value():
        libraries[PhotoSource.PIXABAY] = PixabayPhotos(settings.pixabay_api_key)
    return PhotoShelf(libraries, EnglishWords(contact).of, _photo_memory())


def _ended(task: asyncio.Task[None]) -> None:
    _drawing.discard(task)
    if not task.cancelled() and (lost := task.exception()) is not None:
        logger.error(_LOG_LOST, error=type(lost).__name__)


def start_picture(run: PictureRun) -> asyncio.Task[None]:
    """Carry ``run`` out while the request that asked for it already answers.

    It is lost with the server; the request is then ended when it is next read.
    """
    task = asyncio.create_task(run.run())
    _drawing.add(task)
    task.add_done_callback(_ended)
    return task


def _export_config(deck: EditorDeck) -> ExportConfig:
    project = deck.project
    return ExportConfig(
        policy_version=project.presentation_policy_version,
        slide_count=len(deck.records),
        template=drawn_template(project),
    )


async def hidden_texts(
    deck: EditorDeck, page: str, looks: Mapping[int, SlideLook]
) -> dict[str, frozenset[int]]:
    """What is wrong with the slides that have ``looks``, by code.

    A text can be too close to what lies behind it, or moved off the slide or onto
    another text.
    """
    from rag_backend.infrastructure.external.playwright_unreadable_text import (
        StyledPage,
        styled_slides,
    )

    found = await styled_slides(
        StyledPage(
            page,
            recolored=[index for index, look in looks.items() if look.recolors],
            moved=[index for index, look in looks.items() if look.moves],
            config=_export_config(deck),
        ),
        partial(drawing_file, deck.project),
    )
    return {
        CODE_TEXT_UNREADABLE: found.unreadable,
        CODE_TEXT_IN_THE_WAY: found.misplaced,
    }


async def overflowing(deck: EditorDeck, page: str) -> frozenset[int]:
    """The slides of ``page`` the export would refuse for the room their text takes."""
    from rag_backend.infrastructure.external.playwright_export import (
        overflowing_slides,
    )

    return await overflowing_slides(
        page, _export_config(deck), partial(drawing_file, deck.project)
    )


__all__ = [
    "hidden_texts",
    "overflowing",
    "photo_shelf",
    "picture_log",
    "slide_drafts",
    "slide_pictures",
    "start_picture",
]
