"""The pictures a slide can get: those a carousel has, and one kept for a slide.

A chosen picture is kept under a name made from its content, beside the pictures of the
slides. It never changes and never goes away, so an undo, an earlier version and the
final files find it.
"""

from __future__ import annotations

import base64
import hashlib
import re
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.domain.constants import SHARED_IMAGES_DIR_NAME
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.author_identity import NO_PHOTO
from rag_backend.domain.models.slide_look import (
    CHOSEN_PICTURES_DIR,
    EARLIER_PICTURES_DIR,
    PhotoCredit,
    chosen_file,
    clean_look,
    look_of,
    picture_of,
)
from rag_backend.modules.slide_editor.constants import (
    CODE_PHOTO_NOT_FREE,
    CODE_PICTURE_GONE,
    CODE_WAITING_FOR_PICTURES,
)
from rag_backend.modules.slide_editor.domain.models import (
    EditorRefusalError,
    SlideWork,
)

_NAME = re.compile(
    r"(?:slide_\d+\.jpg|earlier/slide_\d+-\d+\.jpg|chosen/[0-9a-f]{32}\.(?:jpg|webp))"
)
_FOLDERS = (CHOSEN_PICTURES_DIR, "", EARLIER_PICTURES_DIR)
_NAME_LENGTH = 32
CREDIT_SUFFIX = ".json"
_SMALL = (264, 330)
_SMALL_QUALITY = 70
_SMALL_URL = "data:image/webp;base64,"
_KEPT_SMALL = 512
"""How many small pictures stay in memory, at a few kilobytes each."""


@dataclass(frozen=True)
class NewPicture:
    """A picture to keep; ``credit`` when it is a photo of others."""

    content: bytes
    suffix: str
    credit: PhotoCredit | None = None


@dataclass(frozen=True)
class KeptPicture:
    """A picture of a carousel, by its place in the carousel's pictures."""

    name: str
    file: Path


def _folder(project: CarouselProject) -> Path | None:
    if not project.output_dir:
        return None
    return Path(project.output_dir) / SHARED_IMAGES_DIR_NAME


def picture_file(project: CarouselProject, name: str) -> Path | None:
    """The picture ``name`` of the carousel; None for anything else in its folder."""
    folder = _folder(project)
    if folder is None or _NAME.fullmatch(name) is None:
        return None
    found = folder / name
    return found if found.is_file() else None


def _newest_first(folder: Path) -> list[Path]:
    files = [each for each in folder.glob("*") if each.is_file()]
    return sorted(files, key=lambda each: each.stat().st_mtime_ns, reverse=True)


def _slide_number(name: str) -> int:
    found = re.match(r"slide_(\d+)", name)
    return int(found[1]) if found else 0


def carousel_pictures(
    project: CarouselProject, *, all_of_them: bool
) -> list[KeptPicture]:
    """The pictures of a carousel, each once: chosen, of the slides, and replaced.

    Without ``all_of_them`` only those of the slides, in their order.
    """
    folder = _folder(project)
    if folder is None:
        return []
    found: dict[str, KeptPicture] = {}
    for place in _FOLDERS if all_of_them else ("",):
        files = _newest_first(folder / place)
        if not place:
            files.sort(key=lambda each: _slide_number(each.name))
        for file in files:
            name = f"{place}/{file.name}" if place else file.name
            if _NAME.fullmatch(name):
                content = _content_name(file) if all_of_them else name
                found.setdefault(content, KeptPicture(name, file))
    return list(found.values())


def _content_name(file: Path) -> str:
    return hashlib.sha256(file.read_bytes()).hexdigest()[:_NAME_LENGTH]


def drawn_picture(project: CarouselProject, picture: str) -> str | None:
    """The picture of a slide, or a replaced one, that the chosen one is a copy of."""
    folder = _folder(project)
    if folder is None:
        return None
    wanted = picture.partition(".")[0]
    for place in ("", f"{EARLIER_PICTURES_DIR}/"):
        for file in sorted((folder / place).glob("slide_*.jpg")):
            if _content_name(file) == wanted:
                return f"{place}{file.name}"
    return None


def keep_picture(project: CarouselProject, new: NewPicture) -> str:
    """Keep a picture for the slides of the carousel; returns its name for a look.

    Its credit is written first, so a photo of others is never there without one. A
    template that draws its own objects has no pictures yet, so it gets a folder.
    """
    folder = _folder(project)
    if folder is not None and artwork_slide_numbers(project) == frozenset():
        folder.mkdir(parents=True, exist_ok=True)
    if folder is None or not folder.is_dir():
        raise EditorRefusalError(CODE_WAITING_FOR_PICTURES)
    return write_picture(folder.parent, new)


def write_picture(root: Path, new: NewPicture) -> str:
    """Write a picture a person chose to the folder ``root``; returns its name."""
    name = hashlib.sha256(new.content).hexdigest()[:_NAME_LENGTH]
    picture = f"{name}{new.suffix}"
    place = root / chosen_file(picture)
    if new.credit is not None:
        credit = new.credit.model_dump_json().encode()
        _write_once(place.with_suffix(CREDIT_SUFFIX), credit, root)
    _write_once(place, new.content, root)
    return picture


def _write_once(place: Path, content: bytes, beside: Path) -> None:
    """Write a file that is not there yet, outside its folder first.

    The files of a carousel are made from a copy of the whole folder, which may be
    taken at any moment.
    """
    if place.is_file():
        return
    place.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=beside) as writing:
        written = Path(writing) / place.name
        written.write_bytes(content)
        written.replace(place)


def credit_of(project: CarouselProject, name: str) -> PhotoCredit | None:
    """The credit kept with the picture ``name``; None when it is no photo of others."""
    file = picture_file(project, name)
    if file is None or file.parent.name != CHOSEN_PICTURES_DIR:
        return None
    return credit_beside(file)


def credit_beside(file: Path) -> PhotoCredit | None:
    """The credit kept beside a chosen picture, if it has one."""
    credit = file.with_suffix(CREDIT_SUFFIX)
    if not credit.is_file():
        return None
    return PhotoCredit.model_validate_json(credit.read_bytes())


def with_credits(
    project: CarouselProject, slides: Sequence[SlideWork]
) -> tuple[SlideWork, ...]:
    """The slides with the credit kept for each picture, whatever a page sent."""
    return tuple(_credited(project, slide) for slide in slides)


def _credited(project: CarouselProject, slide: SlideWork) -> SlideWork:
    look = look_of(slide.look)
    if look is None or look.backdrop is None:
        return slide
    picture = look.backdrop.picture
    kept = credit_of(project, f"{CHOSEN_PICTURES_DIR}/{picture}") if picture else None
    if kept == look.backdrop.credit:
        return slide
    backdrop = look.backdrop.model_copy(update={"credit": kept})
    credited = look.model_copy(update={"backdrop": backdrop})
    return replace(slide, look=clean_look(credited.model_dump()))


def refuse_gone_pictures(
    project: CarouselProject, before: Sequence[SlideWork], after: Sequence[SlideWork]
) -> None:
    """Refuse a look that newly names a picture this carousel does not keep."""
    known = {slide.index: picture_of(slide.look) for slide in before}
    signed = {slide.index: _signed_with(slide) for slide in before}
    for slide in after:
        photo = _signed_with(slide)
        if photo is not None and photo != signed.get(slide.index):
            _refuse_as_signature(project, photo, slide.index)
        picture = picture_of(slide.look)
        if picture is None or picture == known.get(slide.index):
            continue
        if picture_file(project, f"{CHOSEN_PICTURES_DIR}/{picture}") is None:
            raise EditorRefusalError(CODE_PICTURE_GONE, slide.index)


def _signed_with(slide: SlideWork) -> str | None:
    """The photo a person signed the slide with."""
    look = look_of(slide.look)
    photo = look.signature.photo if look and look.signature else None
    return None if photo == NO_PHOTO else photo


def _refuse_as_signature(project: CarouselProject, photo: str, index: int) -> None:
    """A signature has no room for a credit, so it takes no photo that needs one."""
    name = f"{CHOSEN_PICTURES_DIR}/{photo}"
    if picture_file(project, name) is None:
        raise EditorRefusalError(CODE_PICTURE_GONE, index)
    if credit_of(project, name) is not None:
        raise EditorRefusalError(CODE_PHOTO_NOT_FREE, index)


def small_picture(file: Path) -> str | None:
    """The picture in a size for a list, as an address that holds it.

    None when the file cannot be read as a picture.
    """
    try:
        return _small(file, file.stat().st_mtime_ns)
    except (OSError, ValueError):
        return None


@lru_cache(maxsize=_KEPT_SMALL)
def _small(file: Path, made: int) -> str:
    del made
    from PIL import Image

    with Image.open(file) as image:
        image.draft("RGB", _SMALL)
        image.thumbnail(_SMALL)
        written = BytesIO()
        image.save(written, "WEBP", quality=_SMALL_QUALITY)
    return _SMALL_URL + base64.b64encode(written.getvalue()).decode("ascii")


__all__ = [
    "CREDIT_SUFFIX",
    "KeptPicture",
    "NewPicture",
    "carousel_pictures",
    "credit_beside",
    "credit_of",
    "drawn_picture",
    "keep_picture",
    "picture_file",
    "refuse_gone_pictures",
    "small_picture",
    "with_credits",
    "write_picture",
]
