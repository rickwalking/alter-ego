"""Preview the photos and the scenes of the next automatic covers.

Usage, where the backend runs (one ``--topic`` per cover)::

    python -m rag_backend.modules.editorial.infrastructure.cover_preview \\
        --project <carousel id> --topic "First topic" --topic "Second topic"

The carousel gives the owner, the company and the language; without ``--topic``
its own title is used. For each topic it prints the photo ids and the direction,
as if the covers before it had been generated. Only the text model is called:
nothing is stored and no image is asked for.

``--generate`` asks the Grok Bot for each cover instead, one at a time and
under the usual caps. The covers are offered in the carousel's cover picker and
slide 1 does not change.
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, inspect
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.cover_photo_rotation import (
    rotate_photos,
)
from rag_backend.application.services.carousel.cover_scene_rules import SceneRules
from rag_backend.domain.constants.cover_scene import LATEST_SCENES, TABLE_COVER_SCENES
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.cover_scene import CoverScene
from rag_backend.modules.business_profile import refuse_tenant_carousel
from rag_backend.modules.editorial.infrastructure.carousel_automation import (
    CarouselAutomationAcl,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_autostart import (
    selected_photos,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
    cover_generation_service,
    cover_generation_task,
    cover_run_wiring,
    utc_now,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_pick import (
    EditorialCoverLibrary,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_scene import (
    SceneBrief,
    scened_cover,
    write_scene,
)

ERR_NO_CAROUSEL = "carousel not found, or it has no owner"


@dataclass(frozen=True, kw_only=True)
class CoverPreview:
    """One automatic cover: its photos and its direction."""

    topic: str
    photo_ids: tuple[UUID, ...]
    direction: str
    written: bool
    status: str = ""

    def text(self) -> str:
        """The preview as printed."""
        source = "written scene" if self.written else "title (no usable scene)"
        photos = ", ".join(str(photo) for photo in self.photo_ids) or "none"
        lines = [f"Topic: {self.topic}", f"Photos: {photos}", f"Direction: {source}"]
        if self.status:
            lines.append(f"Generation: {self.status}")
        return "\n".join([*lines, self.direction, ""])


@dataclass(frozen=True)
class _History:
    library: tuple[UUID, ...]
    last_used: dict[UUID, datetime]
    latest: tuple[CoverScene, ...]
    owner_name: str


def _has_scene_table(connection: Connection) -> bool:
    return bool(inspect(connection).has_table(TABLE_COVER_SCENES))


def _create_scene_table(connection: Connection) -> None:
    from rag_backend.infrastructure.database.config import Base

    table = Base.metadata.tables[TABLE_COVER_SCENES]
    table.create(connection, checkfirst=True)


async def _carousel(session: AsyncSession, project_id: str) -> CarouselProject:
    project = await CarouselAutomationAcl(session).load_project(project_id)
    if project is None or not project.owner_id:
        raise SystemExit(ERR_NO_CAROUSEL)
    refuse_tenant_carousel(project)
    return project


async def _history(session: AsyncSession, project: CarouselProject) -> _History:
    """The owner's library and earlier covers; no scenes before their first release."""
    from rag_backend.modules.editorial.infrastructure.cover_history import CoverHistory

    owner_id = project.owner_id or ""
    history = CoverHistory(session)
    library = await EditorialCoverLibrary(session).photos(owner_id)
    kept = await (await session.connection()).run_sync(_has_scene_table)
    return _History(
        library=tuple(asset.id for asset in library),
        last_used=await history.photo_uses(owner_id),
        latest=await history.latest_scenes(project) if kept else (),
        owner_name=await history.owner_name(owner_id),
    )


async def preview_covers(
    project_id: str, topics: Sequence[str]
) -> tuple[CoverPreview, ...]:
    """The next automatic covers of the carousel's owner, one per topic."""
    from rag_backend.infrastructure.database.config import get_session_maker

    async with get_session_maker()() as session:
        project = await _carousel(session, project_id)
        history = await _history(session, project)
    latest = history.latest
    previews: list[CoverPreview] = []
    for topic in topics or [project.topic]:
        photos = rotate_photos(history.library, history.last_used)
        history.last_used.update(dict.fromkeys(photos, utc_now()))
        rules = SceneRules(latest=latest, owner_name=history.owner_name)
        scene = await write_scene(SceneBrief(project=project, topic=topic, rules=rules))
        if scene is not None:
            latest = (scene, *latest)[:LATEST_SCENES]
        previews.append(
            CoverPreview(
                topic=topic,
                photo_ids=photos,
                direction=scene.direction() if scene else topic,
                written=scene is not None,
            )
        )
    return tuple(previews)


async def generate_samples(
    project_id: str, topics: Sequence[str]
) -> tuple[CoverPreview, ...]:
    """Generate one real cover per topic, in turn, without touching slide 1."""
    from rag_backend.infrastructure.database.config import get_session_maker

    async with get_session_maker()() as session:
        project = await _carousel(session, project_id)
        await (await session.connection()).run_sync(_create_scene_table)
        await session.commit()
    samples = [await _sample(project, topic) for topic in topics or [project.topic]]
    return tuple(samples)


async def _sample(project: CarouselProject, topic: str) -> CoverPreview:
    """One cover through the usual request, scene and background run."""
    from rag_backend.agents.cover_generation_prompts import cover_prompt_for
    from rag_backend.application.services.carousel.cover_generation import (
        StartCoverGeneration,
    )
    from rag_backend.infrastructure.database.config import get_session_maker

    owner_id = project.owner_id or ""
    async with get_session_maker()() as session:
        photos = await selected_photos(session, owner_id)
        wiring = cover_run_wiring(cover_prompt_for(len(photos)))
        started = await cover_generation_service(session).start(
            StartCoverGeneration(
                project=project,
                user_id=owner_id,
                photo_ids=photos,
                prompt=topic,
                confirmed=True,
            )
        )
    wiring, run = await scened_cover(wiring, started, project)
    status = await cover_generation_task(wiring, run)()
    return CoverPreview(
        topic=topic,
        photo_ids=photos,
        direction=run.prompt,
        written=run.prompt != started.prompt,
        status=f"{run.generation.id} {status.value}",
    )


async def _run(args: argparse.Namespace) -> None:
    from rag_backend.infrastructure.config.settings import get_settings
    from rag_backend.infrastructure.database.config import attach_db, close_db

    attach_db(get_settings().database_url)
    make = generate_samples if args.generate else preview_covers
    try:
        for preview in await make(args.project, args.topic):
            print(preview.text())
    finally:
        await close_db()


def main(argv: Sequence[str] | None = None) -> None:
    """Parse the arguments and print the covers."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--topic", action="append", default=[])
    parser.add_argument("--generate", action="store_true")
    asyncio.run(_run(parser.parse_args(argv)))


if __name__ == "__main__":
    main()


__all__ = ["CoverPreview", "generate_samples", "main", "preview_covers"]
