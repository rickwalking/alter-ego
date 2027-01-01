"""Which slides of a finished carousel have no picture, or one with nothing on it."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from rag_backend.application.services.carousel.artifact_path_safety import (
    resolve_confined_slide_image,
)
from rag_backend.application.services.carousel.image_artwork import (
    pictured_slides,
)
from rag_backend.application.services.carousel.nodes.images import IMAGE_SLIDE_TYPES
from rag_backend.application.services.pictures.version import picture_version
from rag_backend.domain.constants import SHARED_IMAGES_DIR_NAME
from rag_backend.domain.constants.carousel_presentation import SEVERITY_WARNING
from rag_backend.domain.constants.final_review_checks import (
    BLANK_PICTURE_MAX_RANGE,
    BLANK_PICTURE_SAMPLE_PX,
    POINT_PICTURE_BLANK,
)
from rag_backend.domain.constants.news_quotes import PRESENTATION_PT_KEY
from rag_backend.domain.constants.playwright_geometry import (
    VIOLATION_SLIDE_ARTWORK_MISSING,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_presentation import SlideValidationViolation
from rag_backend.domain.models.slide_look import LOOK_KEY, look_of

Record = Mapping[str, object]
_INDEX, _TYPE = "slide_index", "slide_type"
_SLIDE_FILE = "slide_{}.jpg"
_LISTS = ("summary_points", "features")
_GREY = "L"
_REMEMBERED_PICTURES = 512
_MESSAGES = {
    VIOLATION_SLIDE_ARTWORK_MISSING: "This slide has no picture",
    POINT_PICTURE_BLANK: "The picture of this slide is one plain colour",
}


@lru_cache(maxsize=_REMEMBERED_PICTURES)
def _is_plain(picture_now: tuple[Path, str | None]) -> bool:
    """Whether a picture, named with its present version, is one plain colour."""
    with Image.open(picture_now[0]) as picture:
        size = (BLANK_PICTURE_SAMPLE_PX, BLANK_PICTURE_SAMPLE_PX)
        picture.draft(_GREY, size)
        channels = picture.convert("RGB").resize(size).split()
    ranges = [channel.getextrema() for channel in channels]
    return all(
        isinstance(low, int | float)
        and isinstance(high, int | float)
        and high - low <= BLANK_PICTURE_MAX_RANGE
        for low, high in ranges
    )


def _lists_points(record: Record) -> bool:
    words = record.get(PRESENTATION_PT_KEY)
    return isinstance(words, Mapping) and any(words.get(each) for each in _LISTS)


def _due(project: CarouselProject, records: Sequence[Record]) -> list[Record]:
    """The records of the slides that are to show a picture."""
    indexes = (each.get(_INDEX) for each in records if _lists_points(each))
    lists = {index for index in indexes if isinstance(index, int)}
    numbers = pictured_slides(project, lists)
    if numbers is None:
        return [each for each in records if each.get(_TYPE) in IMAGE_SLIDE_TYPES]
    return [each for each in records if each.get(_INDEX) in numbers]


def _picture_code(root: Path, record: Record) -> str | None:
    """What is wrong with the picture the slide shows; None when nothing is."""
    look = look_of(record.get(LOOK_KEY))
    if look is not None and look.hides_picture:
        return None
    if look is not None and look.picture_file is not None:
        chosen = root / look.picture_file
        file = chosen if chosen.is_file() else None
    else:
        name = _SLIDE_FILE.format(record.get(_INDEX))
        file = resolve_confined_slide_image(root / SHARED_IMAGES_DIR_NAME, name)
    if file is None:
        return VIOLATION_SLIDE_ARTWORK_MISSING
    try:
        return POINT_PICTURE_BLANK if _is_plain((file, picture_version(file))) else None
    except UnidentifiedImageError:
        return VIOLATION_SLIDE_ARTWORK_MISSING


def picture_points(
    project: CarouselProject, records: Sequence[Record]
) -> list[SlideValidationViolation]:
    """The slides that should show a picture and do not.

    A file that is no picture counts as none. Raises ``FileNotFoundError`` when the
    carousel has no folder to look in, and ``OSError`` for a file that cannot be read:
    then nothing is known.
    """
    due = _due(project, records)
    if not due:
        return []
    root = Path(project.output_dir or "")
    if not project.output_dir or not root.is_dir():
        raise FileNotFoundError(SHARED_IMAGES_DIR_NAME)
    found: list[SlideValidationViolation] = []
    for record in due:
        number, code = record.get(_INDEX), _picture_code(root, record)
        if code is not None and isinstance(number, int):
            found.append(
                SlideValidationViolation(
                    code=code,
                    message=_MESSAGES[code],
                    slide_index=number,
                    severity=SEVERITY_WARNING,
                )
            )
    return found


__all__ = ["picture_points"]
