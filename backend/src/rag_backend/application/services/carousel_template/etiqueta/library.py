"""The object drawings: which file, on which grounds, and how labels are written in."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import structlog

from rag_backend.application.services.carousel_template.etiqueta.label import (
    LabelBox,
    LabelText,
    hand_text,
    paper_label,
)
from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.presentation_roles import (
    ROLE_HOOK,
    ROLE_IMPACT,
    ROLE_NEWS,
    ROLE_TWIST,
    ROLE_VERDICT,
)
from rag_backend.domain.slide_objects import (
    OBJECT_KEYS,
    SLIDE_OBJECTS,
    VISUAL_OBJECT,
    clean_visual,
    label_texts,
)

logger = structlog.get_logger(__name__)

_OBJECTS_DIR = Path(__file__).parent / "objects"
_SLOT = re.compile(r"<slot\s(?P<attributes>[^>]*)/>")
_ATTRIBUTE = re.compile(r'([a-z]+)="([^"]*)"')
_KIND_LABEL = "label"
_ON_DARK = "on-dark"

GOIABA, MATA, CEU, LOUCA = "goiaba", "mata", "ceu", "louca"

OBJECT_GROUNDS: Mapping[str, tuple[str, ...]] = {
    "lunchbox": (GOIABA, LOUCA, MATA),
    "mugs": (CEU, LOUCA),
    "torn_label": (MATA, GOIABA, CEU),
    "folder": (LOUCA, GOIABA, CEU),
    "envelope": (GOIABA, MATA),
    "sheet": (GOIABA, MATA, LOUCA),
    "keys": (MATA, GOIABA, CEU),
    "notebook": (CEU, LOUCA, MATA),
    "drawer": (GOIABA, LOUCA),
    "phone": (CEU, GOIABA, LOUCA),
    "calendar": (MATA, CEU, LOUCA),
    "coat_hook": (LOUCA, CEU),
}
_FALLBACKS: Mapping[str, str] = {
    ROLE_HOOK: "lunchbox",
    ROLE_NEWS: "calendar",
    ROLE_IMPACT: "notebook",
    ROLE_TWIST: "envelope",
    ROLE_VERDICT: "folder",
}
_LABEL_PLACES = {item.key: len(item.labels) for item in SLIDE_OBJECTS}
_ROLE_CYCLE = ("sheet", "folder", "calendar", "notebook")


@dataclass(frozen=True)
class DrawnObject:
    """An object of the library and its label texts in one language.

    ``keeps_blank`` draws a label nobody wrote on, with only its printed name, as the
    carousels of the first edition have it.
    """

    key: str
    labels: tuple[str, ...] = ()
    keeps_blank: bool = False


@dataclass(frozen=True)
class ObjectRequest:
    """The slide an object is chosen for."""

    role: str
    slide_number: int
    language: str


def chosen_object(visual: object, request: ObjectRequest) -> DrawnObject:
    """The slide's object; an unknown one becomes the role's own, and is logged."""
    cleaned = clean_visual(visual)
    fallback = _FALLBACKS.get(
        request.role, _ROLE_CYCLE[request.slide_number % len(_ROLE_CYCLE)]
    )
    if cleaned is None or cleaned[VISUAL_OBJECT] not in OBJECT_KEYS:
        logger.warning(
            "slide_object_unknown",
            slide_number=request.slide_number,
            requested=cleaned[VISUAL_OBJECT] if cleaned else None,
            used=fallback,
        )
        return DrawnObject(fallback)
    return DrawnObject(
        str(cleaned[VISUAL_OBJECT]), label_texts(cleaned, request.language)
    )


def requested_object(visual: object) -> str:
    """The object key the slide asked for, known or not."""
    cleaned = clean_visual(visual)
    return str(cleaned[VISUAL_OBJECT]) if cleaned else ""


def object_labels(visual: object, language: str) -> tuple[str, ...]:
    """The label texts the slide's object has a place for."""
    places = _LABEL_PLACES.get(requested_object(visual), 0)
    return label_texts(visual, language)[:places]


@lru_cache(maxsize=len(OBJECT_KEYS))
def _drawing(key: str) -> str:
    return (_OBJECTS_DIR / f"{key}.svg").read_text(encoding="utf-8")


def _at(labels: Sequence[str], index: str | None) -> str:
    position = int(index) if index is not None else len(labels)
    return labels[position] if position < len(labels) else ""


def draw_object(item: DrawnObject, language: str) -> str:
    """The object's SVG with its labels written in."""

    def write(match: re.Match[str]) -> str:
        slot = dict(_ATTRIBUTE.findall(match["attributes"]))
        box = LabelBox(
            *(float(slot[name]) for name in ("x", "y", "w", "h")),
            r=float(slot.get("r", 0)),
        )
        text = _at(item.labels, slot["n"])
        if slot["kind"] == _KIND_LABEL:
            if not text and not item.keeps_blank:
                return ""
            field = slot.get("en" if language == LANGUAGE_EN else "pt", "")
            return paper_label(
                LabelText(
                    lines=(text,) if text else (),
                    field=field,
                    struck=_at(item.labels, slot.get("struck")),
                ),
                box,
            )
        written = hand_text(text, box, anchor=slot.get("anchor", "middle"))
        if slot.get("class") == _ON_DARK:
            return f'<g class="{_ON_DARK}">{written}</g>'
        return written

    return _SLOT.sub(write, _drawing(item.key))


__all__ = [
    "CEU",
    "GOIABA",
    "LOUCA",
    "MATA",
    "OBJECT_GROUNDS",
    "DrawnObject",
    "ObjectRequest",
    "chosen_object",
    "draw_object",
    "label_texts",
    "object_labels",
    "requested_object",
]
