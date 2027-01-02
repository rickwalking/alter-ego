"""The photo a company chose for the cover, as the look of slide 1.

It is put there once, when the first texts are written. From then on the slide is the
person's: a photo changed or taken off in the editor stays so, also when the texts are
written again.
"""

from __future__ import annotations

from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.editorial_distribution_pack import (
    load_carousel_project,
)
from rag_backend.application.services.carousel.image_artwork import COVER_SLIDE
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_LOCALIZED_SLIDES,
    STATE_FIELD_PROJECT_ID,
    STATE_FIELD_SLIDE_DRAFTS,
    STATE_FIELD_SLIDE_INDEX,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.slide_look import (
    LOOK_KEY,
    Backdrop,
    SlideLook,
    clean_look,
    look_of,
)
from rag_backend.modules.business_profile import carousel_profile

Record = Mapping[str, object]


def _records(values: Record, key: str) -> list[dict[str, object]]:
    raw = values.get(key)
    items = raw if isinstance(raw, list) else []
    return [dict(each) for each in items if isinstance(each, Mapping)]


def _cover_of(records: list[dict[str, object]]) -> Record | None:
    found = (e for e in records if e.get(STATE_FIELD_SLIDE_INDEX) == COVER_SLIDE)
    return next(found, None)


def _wanted(project: CarouselProject, before: Record | None) -> Backdrop | None:
    """What the slide showed before, or the chosen photo when there was no slide."""
    if before is not None:
        look = look_of(before.get(LOOK_KEY))
        return look.backdrop if look is not None and look.picture_file else None
    cover = carousel_profile(project).visual.cover
    if cover is None:
        return None
    return Backdrop(picture=cover.picture, credit=cover.credit)


def _with_backdrop(record: dict[str, object], backdrop: Backdrop) -> dict[str, object]:
    """``record`` with the photo, unless its look says what lies there."""
    look = look_of(record.get(LOOK_KEY)) or SlideLook()
    if record.get(STATE_FIELD_SLIDE_INDEX) != COVER_SLIDE or look.backdrop is not None:
        return record
    worn = look.model_copy(update={"backdrop": backdrop})
    return {**record, LOOK_KEY: clean_look(worn.model_dump())}


def cover_updates(
    project: CarouselProject, state: Record, updates: Record
) -> dict[str, object]:
    """The slides of ``updates`` with the photo on the first one; empty without it."""
    if carousel_profile(project).visual.cover is None:
        return {}
    before = _cover_of(_records(state, STATE_FIELD_LOCALIZED_SLIDES))
    backdrop = _wanted(project, before)
    if backdrop is None:
        return {}
    return {
        key: [_with_backdrop(each, backdrop) for each in records]
        for key in (STATE_FIELD_LOCALIZED_SLIDES, STATE_FIELD_SLIDE_DRAFTS)
        if (records := _records(updates, key))
    }


async def put_cover_on(
    db: AsyncSession | None, state: Record, updates: dict[str, object]
) -> None:
    """Put the photo on slide 1 of ``updates`` (in place), where one was chosen."""
    project_id = str(state.get(STATE_FIELD_PROJECT_ID) or "")
    if db is None or not project_id:
        return
    project = await load_carousel_project(db, project_id)
    if project is not None:
        updates.update(cover_updates(project, state, updates))


__all__ = ["cover_updates", "put_cover_on"]
