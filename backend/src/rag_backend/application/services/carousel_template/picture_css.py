"""How a picture a person placed, cut or filtered is drawn, on any template."""

from __future__ import annotations

from collections.abc import Sequence

from rag_backend.domain.models.slide_look import Backdrop

_UNCHANGED = 100
_PLAIN_FOCUS = (50, 25)
_BLUR_GROWTH = 0.004
"""How much larger a blurred picture is drawn, per pixel, to hide its soft edges."""


def styled_rule(name: str, targets: Sequence[str], body: str) -> str:
    """One rule for ``targets`` inside the slide called ``name``."""
    return f"  {', '.join(f'{name} {each}'.strip() for each in targets)} {{ {body} }}\n"


def _filters(backdrop: Backdrop) -> str:
    """The filters that change something, or nothing."""
    given = {
        "brightness": backdrop.brightness,
        "contrast": backdrop.contrast,
        "saturate": backdrop.saturation,
    }
    found = [
        f"{name}({value}%)" for name, value in given.items() if value != _UNCHANGED
    ]
    if backdrop.blur:
        found.append(f"blur(calc({backdrop.blur} * var(--px)))")
    return f"filter: {' '.join(found)} !important;" if found else ""


def picture_rules(name: str, places: Sequence[str], backdrop: Backdrop) -> str:
    """The rules of a picture inside ``places`` of the slide called ``name``.

    ``--px`` is one pixel of the 1080x1350 file.
    """
    moved = backdrop.focus_x is not None or backdrop.focus_y is not None
    across, down = (
        plain if given is None else given
        for given, plain in zip(
            (backdrop.focus_x, backdrop.focus_y), _PLAIN_FOCUS, strict=True
        )
    )
    scale = backdrop.zoom / 100 * (1 + backdrop.blur * _BLUR_GROWTH)
    body = [
        f"object-position: {across}% {down}% !important;" if moved else "",
        f"transform-origin: {across}% {down}%; transform: scale({scale:.4g});"
        if scale != 1
        else "",
        _filters(backdrop),
    ]
    rules = ""
    if any(body):
        rules = styled_rule(
            name,
            [f"{each} img" for each in places],
            " ".join(each for each in body if each),
        )
    if backdrop.effect == "dots":
        size = "calc(14 * var(--px))"
        rules += styled_rule(
            name,
            [f"{each}::before" for each in places],
            'content: ""; position: absolute; inset: 0; z-index: 1; '
            "background: radial-gradient(circle, transparent 38%, #000 46%) "
            f"0 0 / {size} {size};",
        )
    return rules


__all__ = ["picture_rules", "styled_rule"]
