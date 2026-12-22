"""How a slide is composed: object and copy, labelled points, checklist, sign-off."""

from __future__ import annotations

import html
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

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
_POINT_TITLE = TextStyle(BODY_FACE, 1.12, (46, 42, 38, 34))
_POINT_BODY = TextStyle(BODY_FACE, 1.25, (34, 31, 28))
_CHECK_TITLE = TextStyle(HEADING_FACE, 1.12, (60, 54, 48, 42))
_CHECK_BODY = TextStyle(BODY_FACE, 1.25, (39, 36, 33))
_POINTS = 3
_TAGS = ((72, 416, -4, 524), (110, 688, 3, 560), (60, 960, -2, 512))
_TAG_WIDTH, _TAG_HEIGHT = 392, 176
_ROW_HEIGHT = 258
_SHEET_TOP = 372


@dataclass(frozen=True)
class SlideCopy:
    """The words of one slide, as the renderer receives them."""

    heading: str
    body: str = ""
    points: tuple[tuple[str, str], ...] = ()


def copy_of(slide: Mapping[str, object]) -> SlideCopy:
    """The slide's heading, body and up to three titled points."""
    items = slide.get("summary_points") or slide.get("features")
    points = [
        (str(item.get("title") or ""), str(item.get("body") or ""))
        for item in (items if isinstance(items, Sequence) else ())
        if isinstance(item, Mapping)
    ]
    return SlideCopy(
        heading=str(slide.get("heading") or ""),
        body=str(slide.get("body") or ""),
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
    room = SLIDE_HEIGHT - used - (_COPY_BOTTOM - _ART_GAP if on_top else 0)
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
    drawing = f'<g transform="{place}">{draw_object(item, language)}</g>'
    return (
        f'{_art(drawing)}<div class="copy {"high" if on_top else "low"}" data-copy>'
        f"{_heading(copy.heading, heading.size)}{paragraph}</div>"
    )


def _point(
    texts: tuple[str, str], styles: tuple[TextStyle, TextStyle], box: Box
) -> str:
    title, body = texts
    share = 0.55 if body else 1
    big = _fit(title, styles[0], Box(box.width, box.height * share))
    small = _fit(body, styles[1], Box(box.width, box.height - big.height))
    note = (
        f'<span style="font-size:{small.size}px">{_render_inline(body)}</span>'
        if body
        else ""
    )
    return (
        f'<b style="font-size:{big.size}px;font-weight:{styles[0].face.weight}">'
        f"{_render_inline(title)}</b>{note}"
    )


def tags_slide(copy: SlideCopy, labels: Sequence[str]) -> str:
    """Three labels, each with the point it names; without labels they are numbered."""
    heading = _fit(copy.heading, _HEADING, Box(_COPY_WIDTH, 290))
    tags: list[str] = []
    items: list[str] = []
    for index, (texts, place) in enumerate(zip(copy.points, _TAGS, strict=False)):
        x, y, turn, left = place
        text = labels[index] if index < len(labels) else str(index + 1)
        tags.append(
            paper_label(
                LabelText(lines=(text,)),
                LabelBox(x, y, _TAG_WIDTH, _TAG_HEIGHT, turn),
            )
        )
        width = SLIDE_WIDTH - 84 - left
        content = _point(texts, (_POINT_TITLE, _POINT_BODY), Box(width, 236))
        items.append(
            f'<li class="tagged" style="left:{left}px;top:{y - 30}px;width:{width}px">'
            f"{content}</li>"
        )
    return (
        f'{_art("".join(tags))}<div class="copy high" data-copy>'
        f'{_heading(copy.heading, heading.size)}</div><ul class="points" data-points>'
        f"{''.join(items)}</ul>"
    )


def checklist_slide(copy: SlideCopy) -> str:
    """A sheet of paper with three boxes to tick."""
    heading = _fit(copy.heading, _HEADING, Box(_COPY_WIDTH, 250))
    rows = max(1, len(copy.points))
    rules = "".join(
        f"M88 {_SHEET_TOP + 18 + _ROW_HEIGHT * row}H992" for row in range(1, rows)
    )
    boxes = "".join(
        f'<path class="box" d="M120 {454 + _ROW_HEIGHT * row}h78v75h-78z"/>'
        for row in range(len(copy.points))
    )
    bottom = _SHEET_TOP + 44 + _ROW_HEIGHT * rows
    sheet = (
        f'<g transform="rotate(-1.6 540 700)"><path filter="url(#cut)" class="paper" '
        f'd="M64 {_SHEET_TOP}H1016V{bottom}H64z"/>'
        f'<path d="{rules}" stroke="var(--ceu-fundo)" stroke-width="3"/>{boxes}</g>'
    )
    items = "".join(
        f'<li class="check" style="top:{430 + _ROW_HEIGHT * row}px">'
        f"{_point(texts, (_CHECK_TITLE, _CHECK_BODY), Box(690, 208))}</li>"
        for row, texts in enumerate(copy.points)
    )
    return (
        f'{_art(sheet)}<div class="copy high" data-copy>'
        f"{_heading(copy.heading, heading.size)}</div>"
        f'<ul class="points" data-points>{items}</ul>'
    )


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
