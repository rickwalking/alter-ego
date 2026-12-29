"""How a slide is composed: object and copy, labelled points, checklist, sign-off."""

from __future__ import annotations

import html
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TypeAlias

from rag_backend.application.services.carousel_template.etiqueta.label import (
    LabelBox,
    LabelText,
    paper_label,
)
from rag_backend.application.services.carousel_template.etiqueta.library import (
    DrawnObject,
    draw_object,
)
from rag_backend.application.services.carousel_template.etiqueta.photo import (
    PrintedPhoto,
    photo_print,
)
from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    BODY_FACE,
    HEADING_FACE,
    Box,
    FittedText,
    SizeRequest,
    TextStyle,
    fit_text,
    stepped,
    widest_word,
)
from rag_backend.application.services.carousel_template.helpers import (
    _plain_text_for_attribute,
    _render_inline,
)
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    handle_with_at,
)
from rag_backend.application.services.carousel_template.text_marks import (
    mark_factor,
    mark_width,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN

SLIDE_WIDTH, SLIDE_HEIGHT = 1080, 1350
_COPY_WIDTH = 912
_COPY_BOTTOM = 150
_COPY_TOP = 96
_COPY_GAP = 30
_ART_HEIGHT = 770
_ART_GAP = 40
_PHOTO_TOP = 84.0
_HEADING = TextStyle(HEADING_FACE, 0.96, (104, 96, 90, 84))
_BODY = TextStyle(BODY_FACE, 1.3, (43, 41, 39))
_LIST_HEADING = TextStyle(HEADING_FACE, 0.96, (104, 96, 90, 84, 76, 68))
_LEAD = TextStyle(BODY_FACE, 1.3, (39, 36, 33, 30))
_LEAD_GAP = 22
_POINT_TITLE = TextStyle(BODY_FACE, 1.12, (46, 42, 38, 34, 30, 28))
_POINT_BODY = TextStyle(BODY_FACE, 1.25, (34, 31, 28, 26, 25, 24))
_CHECK_TITLE = TextStyle(HEADING_FACE, 1.12, (60, 54, 48, 42, 38, 34, 30))
_CHECK_BODY = TextStyle(BODY_FACE, 1.25, (39, 36, 33, 30, 27, 25, 24))
_POINTS = 4
_ROOMY_POINTS, _LEAD_ROOM = 3, 170
_CROWDED_HEADING, _CROWDED_LEAD = 170, 110
_NOTE_GAP = 6
_LIST_BOTTOM = 1232
_TAGS_TOP, _TAG_PITCH = 416, 272
_TAG_WIDTH, _TAG_HEIGHT = 392, 176
_TAGGED_WIDTH = 436
_TAG_PLACES = ((72, -4, 524), (110, 3, 560), (60, -2, 512), (96, 2, 548))
_SHEET_TOP, _ROW_HEIGHT = 372, 258
_SHEET_EDGE = 44


_NUMBER_WITH_HYPHEN = re.compile(r"\d+(?:-\w+)+")

_PointStyles: TypeAlias = tuple[TextStyle, TextStyle]

SIGN_OFF_LINES = 2


@dataclass(frozen=True)
class SlideCopy:
    """The words of one slide, as the renderer receives them."""

    heading: str
    body: str = ""
    points: tuple[tuple[str, str], ...] = ()


def _one_line(text: object) -> str:
    return " ".join(str(text or "").split())


def copy_of(slide: Mapping[str, object]) -> SlideCopy:
    """The slide's heading, body and titled points; the opening strip backs the body.

    Line breaks become spaces: the sizes are chosen for running text.
    """
    items = slide.get("summary_points") or slide.get("features")
    points = [
        (_one_line(item.get("title")), _one_line(item.get("body")))
        for item in (items if isinstance(items, Sequence) else ())
        if isinstance(item, Mapping)
    ]
    return SlideCopy(
        heading=_one_line(slide.get("heading")),
        body=_one_line(slide.get("body") or slide.get("tldr_strip")),
        points=tuple(points[:_POINTS]),
    )


def _narrowed(box: Box, text: str) -> Box:
    """``box`` as the template's own font would see it, for a wider or narrower one."""
    return replace(box, width=box.width / mark_width(text))


def _fit(text: str, style: TextStyle, box: Box) -> FittedText:
    """The template's size of ``text``, and the one a person asked for."""
    plain, box = _plain_text_for_attribute(text), _narrowed(box, text)
    fitted = fit_text(plain, style, box)
    return stepped(plain, fitted, SizeRequest(style, box, mark_factor(text)))


def _under(style: TextStyle, heading_size: int) -> TextStyle:
    """``style`` with only the sizes at most half the heading's."""
    sizes = tuple(size for size in style.sizes if size * 2 <= heading_size)
    return replace(style, sizes=sizes or style.sizes[-1:])


def _heading(text: str, size: int) -> str:
    """The heading; a number and what is hyphenated to it stay on one line."""
    whole = _NUMBER_WITH_HYPHEN.sub(
        r'<span class="whole">\g<0></span>', _render_inline(text)
    )
    return f'<h2 style="font-size:{size}px">{whole}</h2>'


def _art(inner: str) -> str:
    return (
        f'<svg class="art" viewBox="0 0 {SLIDE_WIDTH} {SLIDE_HEIGHT}" '
        f'aria-hidden="true">{inner}</svg>'
    )


def _art_place(taken: float, *, on_top: bool) -> str:
    """Where the drawing goes: the space the copy leaves, never above its own size."""
    used = (_COPY_TOP if on_top else _COPY_BOTTOM) + taken + _ART_GAP
    room = SLIDE_HEIGHT - used - (_COPY_BOTTOM - 20 if on_top else 0)
    scale = min(1.0, room / _ART_HEIGHT)
    top = used + (room - _ART_HEIGHT * scale) / 2 if on_top else 0
    left = SLIDE_WIDTH * (1 - scale) / 2
    return f"translate({left:.1f} {top:.1f}) scale({scale:.3f})"


def _beside_art(copy: SlideCopy, *, on_top: bool) -> tuple[str, float]:
    """The copy of a slide with a drawing or a photo, and how much height it takes."""
    heading = _fit(copy.heading, _HEADING, Box(_COPY_WIDTH, 305))
    taken, paragraph = heading.height, ""
    if copy.body:
        body = _fit(copy.body, _under(_BODY, heading.size), Box(_COPY_WIDTH, 290))
        taken += body.height + _COPY_GAP
        text = _render_inline(copy.body)
        paragraph = f'<p style="font-size:{body.shown}px">{text}</p>'
    html_text = (
        f'<div class="copy {"high" if on_top else "low"}" data-copy>'
        f"{_heading(copy.heading, heading.shown)}{paragraph}</div>"
    )
    return html_text, taken


def object_slide(copy: SlideCopy, item: DrawnObject, options: tuple[str, bool]) -> str:
    """An object and its copy; ``options`` is (language, copy on top)."""
    language, on_top = options
    words, taken = _beside_art(copy, on_top=on_top)
    place = _art_place(taken, on_top=on_top)
    drawing = f'<g data-art transform="{place}">{draw_object(item, language)}</g>'
    return f"{_art(drawing)}{words}"


def photo_slide(copy: SlideCopy, photo: PrintedPhoto, *, on_top: bool) -> str:
    """A printed photo in the place of the object, as large as the copy leaves it."""
    words, taken = _beside_art(copy, on_top=on_top)
    if on_top:
        top = _COPY_TOP + taken + _ART_GAP
        bottom = float(SLIDE_HEIGHT - _COPY_BOTTOM + 20)
    else:
        top, bottom = _PHOTO_TOP, SLIDE_HEIGHT - _COPY_BOTTOM - taken - _ART_GAP
    return f"{photo_print(photo, (top, bottom))}{words}"


@dataclass(frozen=True)
class _Header:
    """The heading and lead above a list, where they end and the heading's size."""

    html: str
    bottom: float
    size: int


def _header(copy: SlideCopy, room: float) -> _Header:
    """The heading and lead of ``copy``, the heading at most ``room`` high."""
    lead_room = _LEAD_ROOM
    if len(copy.points) > _ROOMY_POINTS:
        room, lead_room = _CROWDED_HEADING, _CROWDED_LEAD
    heading = _fit(copy.heading, _LIST_HEADING, Box(_COPY_WIDTH, room))
    lead, bottom = "", _COPY_TOP + heading.height
    if copy.body:
        fitted = _fit(
            copy.body, _under(_LEAD, heading.size), Box(_COPY_WIDTH, lead_room)
        )
        lead = f'<p style="font-size:{fitted.shown}px">{_render_inline(copy.body)}</p>'
        bottom += _LEAD_GAP + fitted.height
    html_text = (
        f'<div class="copy high" data-copy style="gap:{_LEAD_GAP}px">'
        f"{_heading(copy.heading, heading.shown)}{lead}</div>"
    )
    return _Header(html_text, bottom, heading.size)


def _point_fits(texts: tuple[str, str], styles: _PointStyles, box: Box) -> bool:
    """Whether a title and its note fit at the first size of each style."""
    height = float(_NOTE_GAP if texts[1] else 0)
    for text, style in zip(texts, styles, strict=True):
        plain, size = _plain_text_for_attribute(text), style.sizes[0]
        room = _narrowed(box, text)
        if widest_word(plain, style.face, size) > room.width:
            return False
        height += fit_text(plain, replace(style, sizes=(size,)), room).height
    return height <= box.height


def _list_styles(styles: _PointStyles, heading_size: int) -> _PointStyles:
    """``styles`` from the first pair whose note is at most half the heading."""
    title, note = styles
    kept = len(_under(note, heading_size).sizes)
    return (
        replace(title, sizes=title.sizes[-kept:]),
        replace(note, sizes=note.sizes[-kept:]),
    )


def _list_sizes(
    points: Sequence[tuple[str, str]], styles: _PointStyles, box: Box
) -> tuple[int, int]:
    """The (title, note) sizes at which every point fits; a list has one pair."""
    title, note = styles
    pairs = list(zip(title.sizes, note.sizes, strict=True))
    for big, small in pairs:
        tried = (replace(title, sizes=(big,)), replace(note, sizes=(small,)))
        if all(_point_fits(texts, tried, box) for texts in points):
            return big, small
    return pairs[-1]


def _asked_sizes(
    texts: tuple[str, str], sizes: tuple[int, int], place: tuple[_PointStyles, Box]
) -> tuple[int, int]:
    """The list's sizes with the steps of this point, as far as the point still fits."""
    factors = mark_factor(texts[0]), mark_factor(texts[1])
    if factors == (1, 1):
        return sizes
    (title, note), box = place
    big, small = (
        round(size * factor) for size, factor in zip(sizes, factors, strict=True)
    )
    while big > sizes[0] or small > sizes[1]:
        tried = (replace(title, sizes=(big,)), replace(note, sizes=(small,)))
        if _point_fits(texts, tried, box):
            break
        big, small = big - (big > sizes[0]), small - (small > sizes[1])
    return big, small


def _point(texts: tuple[str, str], weight: int | None, sizes: tuple[int, int]) -> str:
    """A titled point at its sizes."""
    title, body = texts
    note = f'<span style="font-size:{sizes[1]}px">{_render_inline(body)}</span>'
    name = (
        f'<b style="font-size:{sizes[0]}px;font-weight:{weight}">'
        f"{_render_inline(title)}</b>"
    )
    return f"{name if title else ''}{note if body else ''}"


def _sized_points(
    points: Sequence[tuple[str, str]], styles: _PointStyles, place: tuple[int, Box]
) -> list[str]:
    """Every point drawn under a heading of ``place``'s size, inside its box."""
    heading_size, box = place
    fitting = _list_styles(styles, heading_size)
    sizes = _list_sizes(points, fitting, box)
    weight = styles[0].face.weight
    return [
        _point(texts, weight, _asked_sizes(texts, sizes, (fitting, box)))
        for texts in points
    ]


def tags_slide(copy: SlideCopy, labels: Sequence[str]) -> str:
    """Labels, each with the point it names; without labels they are numbered."""
    header = _header(copy, 290)
    top = max(_TAGS_TOP, header.bottom + 34)
    pitch = min(_TAG_PITCH, (_LIST_BOTTOM - top) / max(1, len(copy.points)))
    height, room = min(_TAG_HEIGHT, pitch - 36), pitch - 14
    place = header.size, Box(_TAGGED_WIDTH, room)
    points = _sized_points(copy.points, (_POINT_TITLE, _POINT_BODY), place)
    tags = items = ""
    for index, (x, turn, left) in enumerate(_TAG_PLACES[: len(copy.points)]):
        box = LabelBox(x, top + pitch * index, _TAG_WIDTH, height, turn)
        text = labels[index] if index < len(labels) else str(index + 1)
        tags += paper_label(LabelText(lines=(text,)), box)
        items += (
            f'<li class="tagged" data-room="{room:.0f}" style="left:{left}px;'
            f'top:{box.y + height / 2:.0f}px;width:{_TAGGED_WIDTH}px">'
            f"{points[index]}</li>"
        )
    return f'{_art(tags)}{header.html}<ul class="points" data-points>{items}</ul>'


def checklist_slide(copy: SlideCopy) -> str:
    """A sheet of paper with boxes to tick."""
    header = _header(copy, 250)
    rows = max(1, len(copy.points))
    top = max(_SHEET_TOP, header.bottom + 30)
    pitch = min(_ROW_HEIGHT, (_LIST_BOTTOM - 14 - _SHEET_EDGE - top) / rows)
    lines = "".join(f"M88 {top + 18 + pitch * row:.0f}H992" for row in range(1, rows))
    boxes = "".join(
        f'<path class="box" d="M120 {top + 82 + pitch * row:.0f}h78v75h-78z"/>'
        for row in range(len(copy.points))
    )
    bottom = top + _SHEET_EDGE + pitch * rows
    sheet = (
        f'<g transform="rotate(-1.6 540 700)"><path filter="url(#cut)" class="paper" '
        f'd="M64 {top:.0f}H1016V{bottom:.0f}H64z"/>'
        f'<path d="{lines}" stroke="var(--ceu-fundo)" stroke-width="3"/>{boxes}</g>'
    )
    room = pitch - 44
    place = header.size, Box(690, room)
    points = _sized_points(copy.points, (_CHECK_TITLE, _CHECK_BODY), place)
    items = "".join(
        f'<li class="check" data-room="{room:.0f}" '
        f'style="top:{top + 54 + pitch * row:.0f}px">'
        f"{point}</li>"
        for row, point in enumerate(points)
    )
    return f'{_art(sheet)}{header.html}<ul class="points" data-points>{items}</ul>'


@dataclass(frozen=True)
class SignOff:
    """What the last slide asks, who signs it and what its label says."""

    sentence: str
    identity: SlideIdentity
    labels: tuple[str, ...]
    language: str


def cta_slide(sign: SignOff) -> str:
    """The profile's sentence under one big label, signed with its mark."""
    size = _fit(sign.sentence, _HEADING, Box(_COPY_WIDTH, 290)).size
    esc = html.escape
    field = ("to" if sign.language == LANGUAGE_EN else "para") if sign.labels else ""
    label = paper_label(
        LabelText(
            lines=sign.labels[:SIGN_OFF_LINES] or (sign.identity.name,), field=field
        ),
        LabelBox(92, 120, 896, 560, -3),
    )
    mark = (
        f'<span data-mark><img src="{esc(sign.identity.avatar_src)}" '
        f'alt="{esc(sign.identity.name)}"/></span>'
        if sign.identity.avatar_src
        else ""
    )
    handle = esc(handle_with_at(sign.identity.handle))
    small = f"<small>{handle}</small>" if handle else ""
    return (
        f'{_art(label)}<div class="copy low" data-copy style="gap:48px">'
        f'{_heading(sign.sentence, min(size, 92))}<div class="signature">{mark}'
        f"<span>{esc(sign.identity.name)}"
        f"{small}</span></div></div>"
    )


__all__ = [
    "SIGN_OFF_LINES",
    "SignOff",
    "SlideCopy",
    "checklist_slide",
    "copy_of",
    "cta_slide",
    "object_slide",
    "photo_slide",
    "tags_slide",
]
