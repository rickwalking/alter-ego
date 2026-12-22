"""The stylesheet and shared SVG filters of the ``etiqueta`` template."""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

from rag_backend.application.services.carousel_template.etiqueta.type_fit import (
    font_data_uri,
)
from rag_backend.domain.constants.visual_templates import (
    ETIQUETA_HAND_FAMILY,
    ETIQUETA_TYPE_FAMILY,
)

_FONT_FACE = (
    "@font-face{{font-family:'{family}';src:url({uri}) format('truetype');"
    "font-weight:{weight};font-display:block}}"
)
_HERE = Path(__file__).parent
_RULES = (_HERE / "template.css").read_text(encoding="utf-8")
SHARED_FILTERS = (_HERE / "filters.svg").read_text(encoding="utf-8").strip()
GRAIN = (
    '<svg class="grain" width="1080" height="1350" aria-hidden="true">'
    '<rect width="100%" height="100%" filter="url(#grain)"/></svg>'
)


@lru_cache(maxsize=1)
def _font_faces() -> str:
    faces = (
        (ETIQUETA_TYPE_FAMILY, "Gabarito.ttf", "400 900"),
        (ETIQUETA_HAND_FAMILY, "GochiHand.ttf", "400"),
    )
    return "\n".join(
        _FONT_FACE.format(family=family, uri=font_data_uri(file), weight=weight)
        for family, file, weight in faces
    )


def stylesheet(colors: Mapping[str, str]) -> str:
    """The template's CSS with the profile's colors."""
    names = "".join(
        f"--{name.replace('_', '-')}:{value};" for name, value in sorted(colors.items())
    )
    families = f"--type:'{ETIQUETA_TYPE_FAMILY}';--hand:'{ETIQUETA_HAND_FAMILY}';"
    return f"{_font_faces()}\n:root{{{names}{families}}}\n{_RULES}"


__all__ = ["GRAIN", "SHARED_FILTERS", "stylesheet"]
