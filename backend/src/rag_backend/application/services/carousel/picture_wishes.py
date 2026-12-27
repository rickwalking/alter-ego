"""What a reviewer asked of the pictures, for all of them or for named slides.

The wishes stand in the carousel's ``custom_visual_details``. One for named slides is
a line of its own that starts with their numbers, and only those slides read it. The
prompt of every other slide stays as it was, so its picture is used again.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from rag_backend.application.services.carousel.named_slides import read_named_slides
from rag_backend.application.services.carousel.types import MAX_SLIDES

_LINE = "\n@slides {numbers}: {note}"
_WISH = re.compile(r"\n@slides ([\d,]+): ([^\n]*)")
_SEPARATOR = ","
_EARLIER_DIR = "earlier"
_EARLIER_NAME = "{stem}-{stamp}{suffix}"


def with_wish(details: str | None, wish: str) -> str:
    """``details`` with one more wish, kept to the slides it names."""
    known = (details or "").strip()
    note = " ".join(wish.split())
    slides = read_named_slides([wish]).among(range(1, MAX_SLIDES + 1))
    if slides is None:
        general = _WISH.sub("", f"\n{known}").strip()
        own = "".join(match.group(0) for match in _WISH.finditer(f"\n{known}"))
        return (f"{general}. {note}" if general else note) + own
    numbers = _SEPARATOR.join(str(number) for number in sorted(slides))
    return known + _LINE.format(numbers=numbers, note=note)


def details_of(details: str | None, slide_number: int) -> str | None:
    """The part of ``details`` that goes into the picture of one slide."""
    if not details or not _WISH.search(f"\n{details}"):
        return details
    text = f"\n{details}"
    own = [
        match.group(2)
        for match in _WISH.finditer(text)
        if str(slide_number) in match.group(1).split(_SEPARATOR)
    ]
    return ". ".join(part for part in (_WISH.sub("", text).strip(), *own) if part)


def keep_earlier_picture(image_path: str) -> None:
    """Put a copy of the picture aside before another one takes its place."""
    path = Path(image_path)
    if not path.is_file():
        return
    folder = path.parent / _EARLIER_DIR
    folder.mkdir(exist_ok=True)
    name = _EARLIER_NAME.format(
        stem=path.stem, stamp=path.stat().st_mtime_ns, suffix=path.suffix
    )
    shutil.copy2(path, folder / name)


__all__ = ["details_of", "keep_earlier_picture", "with_wish"]
