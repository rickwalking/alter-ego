"""How a slide is composed: object and copy, labelled points, checklist, sign-off."""

from __future__ import annotations

import html
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.etiqueta.label import (
    LabelBox,
    LabelText,
    paper_label,
)
from rag_backend.application.services.carousel_template.etiqueta.library import (
    DrawnObject,
    draw_object,
)
from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    BODY_FACE,
    HEADING_FACE,
    Box,
    FittedText,
    TextStyle,
    fit_text,
)
from rag_backend.application.services.carousel_template.helpers import (
    _plain_text_for_attribute,
    _render_inline,
)
from rag_backend.application.services.carousel_template.identity import (
    SlideIdentity,
    handle_with_at,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN

SLIDE_WIDTH, SLIDE_HEIGHT = 1080, 1350
_COPY_WIDTH = 912
_COPY_BOTTOM = 150
_COPY_TOP = 96
_COPY_GAP = 30
_ART_HEIGHT = 770
_ART_GAP = 40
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
_TAG_PLACES = ((72, -4, 524), (110, 3, 560), (60, -2, 512), (96, 2, 548))
_SHEET_TOP, _ROW_HEIGHT = 372, 258
_SHEET_EDGE = 44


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


def _fit(text: str, style: TextStyle, box: Box) -> FittedText:
    return fit_text(_plain_text_for_attribute(text), style, box)


def _heading(text: str, size: int) -> str:
    return f'<h2 style="font-size:{size}px">{_render_inline(text)}</h2>'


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


def object_slide(copy: SlideCopy, item: DrawnObject, options: tuple[str, bool]) -> str:
    """An object and its copy; ``options`` is (language, copy on top)."""
    language, on_top = options
    heading = _fit(copy.heading, _HEADING, Box(_COPY_WIDTH, 305))
    taken, paragraph = heading.height, ""
    if copy.body:
        body = _fit(copy.body, _BODY, Box(_COPY_WIDTH, 290))
        taken += body.height + _COPY_GAP
        text = _render_inline(copy.body)
        paragraph = f'<p style="font-size:{body.size}px">{text}</p>'
    place = _art_place(taken, on_top=on_top)
    drawing = f'<g data-art transform="{place}">{draw_object(item, language)}</g>'
    return (
        f'{_art(drawing)}<div class="copy {"high" if on_top else "low"}" data-copy>'
        f"{_heading(copy.heading, heading.size)}{paragraph}</div>"
    )


def _header(copy: SlideCopy, room: float) -> tuple[str, float]:
    """The heading and lead above a list, and where they end."""
    lead_room = _LEAD_ROOM
    if len(copy.points) > _ROOMY_POINTS:
        room, lead_room = _CROWDED_HEADING, _CROWDED_LEAD
    heading = _fit(copy.heading, _LIST_HEADING, Box(_COPY_WIDTH, room))
    lead, bottom = "", _COPY_TOP + heading.height
    if copy.body:
        fitted = _fit(copy.body, _LEAD, Box(_COPY_WIDTH, lead_room))
        lead = f'<p style="font-size:{fitted.size}px">{_render_inline(copy.body)}</p>'
        bottom += _LEAD_GAP + fitted.height
    html_text = (
        f'<div class="copy high" data-copy style="gap:{_LEAD_GAP}px">'
        f"{_heading(copy.heading, heading.size)}{lead}</div>"
    )
    return html_text, bottom


def _point(
    texts: tuple[str, str], styles: tuple[TextStyle, TextStyle], box: Box
) -> str:
    """A titled point; title and note step down together until both fit."""
    title, body = texts
    big = small = FittedText(0, 0)
    for size, note_size in zip(styles[0].sizes, styles[1].sizes, strict=True):
        big = _fit(title, replace(styles[0], sizes=(size,)), box)
        small = _fit(body, replace(styles[1], sizes=(note_size,)), box)
        gap = _NOTE_GAP if body else 0
        if big.height + gap + small.height <= box.height:
            break
    note = (
        f'<span style="font-size:{small.size}px">{_render_inline(body)}</span>'
        if body
        else ""
    )
    return (
        f'<b style="font-size:{big.size}px;font-weight:{styles[0].face.weight}">'
        f"{_render_inline(title)}</b>{note}"
    )


def _tagged_point(
    texts: tuple[str, str], label: LabelBox, places: tuple[int, float]
) -> str:
    """The point beside its label; ``places`` is (left edge, room for it)."""
    left, room = places
    width = SLIDE_WIDTH - 84 - left
    content = _point(texts, (_POINT_TITLE, _POINT_BODY), Box(width, room))
    return (
        f'<li class="tagged" data-room="{room:.0f}" style="left:{left}px;'
        f'top:{label.y + label.h / 2:.0f}px;width:{width}px">{content}</li>'
    )


def tags_slide(copy: SlideCopy, labels: Sequence[str]) -> str:
    """Labels, each with the point it names; without labels they are numbered."""
    header, header_bottom = _header(copy, 290)
    top = max(_TAGS_TOP, header_bottom + 34)
    pitch = min(_TAG_PITCH, (_LIST_BOTTOM - top) / max(1, len(copy.points)))
    tags = items = ""
    for index, (x, turn, left) in enumerate(_TAG_PLACES[: len(copy.points)]):
        height = min(_TAG_HEIGHT, pitch - 36)
        box = LabelBox(x, top + pitch * index, _TAG_WIDTH, height, turn)
        text = labels[index] if index < len(labels) else str(index + 1)
        tags += paper_label(LabelText(lines=(text,)), box)
        items += _tagged_point(copy.points[index], box, (left, pitch - 14))
    return f'{_art(tags)}{header}<ul class="points" data-points>{items}</ul>'


def checklist_slide(copy: SlideCopy) -> str:
    """A sheet of paper with boxes to tick."""
    header, header_bottom = _header(copy, 250)
    rows = max(1, len(copy.points))
    top = max(_SHEET_TOP, header_bottom + 30)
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
    items = "".join(
        f'<li class="check" data-room="{room:.0f}" '
        f'style="top:{top + 54 + pitch * row:.0f}px">'
        f"{_point(texts, (_CHECK_TITLE, _CHECK_BODY), Box(690, room))}</li>"
        for row, texts in enumerate(copy.points)
    )
    return f'{_art(sheet)}{header}<ul class="points" data-points>{items}</ul>'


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
        LabelText(lines=sign.labels[:2] or (sign.identity.name,), field=field),
        LabelBox(92, 120, 896, 560, -3),
    )
    mark = (
        f'<span data-mark><img src="{esc(sign.identity.avatar_src)}" '
        f'alt="{esc(sign.identity.name)}"/></span>'
        if sign.identity.avatar_src
        else ""
    )
    return (
        f'{_art(label)}<div class="copy low" data-copy style="gap:48px">'
        f'{_heading(sign.sentence, min(size, 92))}<div class="signature">{mark}'
        f"<span>{esc(sign.identity.name)}"
        f"<small>{esc(handle_with_at(sign.identity.handle))}</small></span></div></div>"
    )


__all__ = [
    "SignOff",
    "SlideCopy",
    "checklist_slide",
    "copy_of",
    "cta_slide",
    "object_slide",
    "tags_slide",
]
