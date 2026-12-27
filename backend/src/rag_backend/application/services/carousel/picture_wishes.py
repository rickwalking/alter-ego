"""What a reviewer asked of the pictures, each wish at the slide it is about.

The wishes stand in the carousel's ``custom_visual_details``: first what every picture is
drawn with, then a line for each slide that has a wish of its own. While the pictures are
reviewed, one more line holds the round: the slides that are drawn again. It stands there
and not in the workflow's state because the image step also runs again when it is decided.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from rag_backend.domain.models.picture_wish import PictureWish
from rag_backend.domain.models.slide_look import EARLIER_PICTURES_DIR
from rag_backend.domain.picture_round import PictureRound

_LINE = "\n@slides {number}: {note}"
_WISH = re.compile(r"\n@slides ([\d,]+): ([^\n]*)")
_ROUND_LINE = "\n@round {round_id}: {numbers}"
_ROUND = re.compile(r"\n@round (\w+): ([\d,]*)")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_SEPARATOR = ","
_JOINT = ". "
_EARLIER_NAME = "{stem}-{stamp}{suffix}"


def joined(*parts: str | None) -> str:
    """The given parts as sentences of one text."""
    return _JOINT.join(
        part.strip().rstrip(".") for part in parts if part and part.strip()
    )


def _general(details: str) -> str:
    return _WISH.sub("", _ROUND.sub("", f"\n{details}")).strip()


def direction_of(details: str | None) -> tuple[str, ...]:
    """The sentences every picture is drawn with."""
    general = _general(details or "")
    return tuple(part for part in _SENTENCE_END.split(general) if part)


def wishes_of(details: str | None) -> dict[int, str]:
    """What was asked of the picture of each slide."""
    wishes: dict[int, str] = {}
    for match in _WISH.finditer(f"\n{details or ''}"):
        for number in map(int, match.group(1).split(_SEPARATOR)):
            wishes[number] = _JOINT.join(filter(None, [wishes.get(number), match[2]]))
    return wishes


def round_of(details: str | None) -> PictureRound | None:
    """The round that limits which pictures are drawn; None when prompts decide."""
    match = _ROUND.search(f"\n{details or ''}")
    if match is None:
        return None
    return PictureRound(
        match[1], frozenset(map(int, filter(None, match[2].split(_SEPARATOR))))
    )


def with_round(details: str | None, drawn: PictureRound | None) -> str:
    """``details`` with ``drawn`` as its only round; None ends the round."""
    known = _ROUND.sub("", f"\n{details or ''}").removeprefix("\n")
    if drawn is None:
        return known
    numbers = _SEPARATOR.join(map(str, sorted(drawn.slides)))
    return known + _ROUND_LINE.format(round_id=drawn.round_id, numbers=numbers)


def with_wishes(details: str | None, wish: PictureWish) -> str:
    """``details`` with the new wish of each slide in the place of its earlier one.

    A sentence of the direction that is about some slides only goes to those.
    """
    sentences = direction_of(details)
    wishes = wishes_of(details)
    for position, slides in wish.misplaced.items():
        for number in slides:
            wishes[number] = joined(wishes.get(number), sentences[position])
    wishes.update({n: " ".join(note.split()) for n, note in wish.pictures.items()})
    general = " ".join(
        sentence
        for position, sentence in enumerate(sentences)
        if position not in wish.misplaced
    )
    lines = [_LINE.format(number=n, note=note) for n, note in sorted(wishes.items())]
    return general + "".join(lines)


def details_of(details: str | None, slide_number: int) -> str | None:
    """The part of ``details`` that goes into the picture of one slide."""
    general = _general(details or "")
    if details is None or general == details.strip():
        return details
    own = wishes_of(details).get(slide_number)
    return _JOINT.join(part for part in (general, own) if part)


def keep_earlier_picture(image_path: str) -> None:
    """Put a copy of the picture aside before another one takes its place."""
    path = Path(image_path)
    if not path.is_file():
        return
    folder = path.parent / EARLIER_PICTURES_DIR
    folder.mkdir(exist_ok=True)
    name = _EARLIER_NAME.format(
        stem=path.stem, stamp=path.stat().st_mtime_ns, suffix=path.suffix
    )
    shutil.copy2(path, folder / name)


__all__ = [
    "details_of",
    "direction_of",
    "joined",
    "keep_earlier_picture",
    "round_of",
    "wishes_of",
    "with_round",
    "with_wishes",
]
