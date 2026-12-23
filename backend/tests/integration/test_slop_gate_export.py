"""The slop gate on the drawn slides, in the browser the exporter uses.

Needs it once per machine: ``uv run playwright install chromium-headless-shell``.

Gherkin: tests/features/slop_gate.feature
"""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import pytest

from rag_backend.domain.constants.slop_rules import VISUAL_FIXES
from tests.support.etiqueta_deck import (
    deck_page,
    export_deck,
    export_violations,
    reference_slides,
)
from tests.support.insurance_deployment import serve_insurance

_THIRD = '[data-etiqueta-slide="3"]'
_FOOT = '<div class="foot" data-foot>'
_BUTTON = '<a style="background:linear-gradient(red,blue)">Saiba mais</a>'
_SVG_PAINT = (
    '<svg><defs><{0} id="g"><stop offset="0"/></{0}>'
    '<filter id="s"><{1} stdDeviation="4"/></filter></defs>'
    '<path d="M0 0h9v9z" fill="{2}" filter="{3}"/></svg>'
)


@pytest.fixture(autouse=True)
def _insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)


def _with_css(css: str) -> str:
    page = deck_page(reference_slides())
    return page.replace("</style>\n</head>", f"{css}</style></head>")


def _with_markup(markup: str) -> str:
    """The reference deck with ``markup`` added to its third slide."""
    start, third = deck_page(reference_slides()).split('data-etiqueta-slide="3"')
    seeded = third.replace(_FOOT, f"{markup}{_FOOT}", 1)
    return f'{start}data-etiqueta-slide="3"{seeded}'


# Scenario: The reference deck has no slop
@pytest.mark.parametrize("language", ["pt", "en"])
@pytest.mark.parametrize("hd", [False, True])
async def test_the_reference_deck_passes(
    tmp_path: Path, language: str, *, hd: bool
) -> None:
    page = deck_page(reference_slides(), language)
    assert len(await export_deck(page, tmp_path, hd=hd)) == 8


# Scenario: The reference deck has no slop
@pytest.mark.parametrize(("letters", "count"), [(50, 4), (63, 1), (80, 3)])
async def test_long_headings_stay_twice_the_body(
    tmp_path: Path, letters: int, count: int
) -> None:
    heading = ("Quem recebe o seguro é a pessoa que está escrita na apólice " * 2)[
        :letters
    ].strip()
    points = [{"title": "Peça", "body": "Guarde."}] * count
    slides = reference_slides()
    slides[2] = replace(slides[2], heading=heading, body="Avise a seguradora.")
    for index in (1, 6):
        slides[index] = replace(slides[index], heading=heading, summary_points=points)
    assert len(await export_deck(deck_page(slides), tmp_path)) == 8


# Scenario: Gradient button
async def test_a_gradient_button_stops_the_export(tmp_path: Path) -> None:
    found = await export_violations(_with_markup(_BUTTON), tmp_path)
    assert ("slop_gradient", 3) in {(each.code, each.slide_number) for each in found}


_SEEDED_CSS = [
    ("slop_gradient", "{}{{background-image:linear-gradient(red,blue)}}"),
    ("slop_gradient", "{} p::after{{content:'';background:conic-gradient(red,blue)}}"),
    ("slop_gradient_orb", "{} .copy{{background-image:radial-gradient(red,blue)}}"),
    ("slop_shadow", "{} .copy{{box-shadow:0 8px 30px #0005}}"),
    ("slop_shadow", "{} h2{{text-shadow:0 0 20px #f2755c}}"),
    ("slop_shadow", "{} .art{{filter:drop-shadow(0 4px 9px #0008)}}"),
    ("slop_blur", "{} .copy{{backdrop-filter:blur(8px)}}"),
    ("slop_blur", "{} .art{{filter:blur(3px)}}"),
    ("slop_side_border", "{} .copy{{border-left:6px solid var(--goiaba)}}"),
    ("slop_radius", "{} .copy{{border-radius:24px}}"),
    ("slop_radius", "{} .copy{{border-radius:50%}}"),
    ("slop_off_palette", "{} h2{{color:#6366f1}}"),
    ("slop_off_palette", "{}{{background:indigo}}"),
    ("slop_off_palette", "{} .art path{{stroke:rgb(99 102 241/.5)}}"),
    ("slop_text_card", "{} .copy{{border:2px solid var(--mata)}}"),
    ("slop_text_card", "{} .copy{{background:var(--etiqueta)}}"),
    ("slop_text_card", "{} .copy{{outline:2px solid var(--mata)}}"),
    (
        "slop_gradient_orb",
        "{}::before{{content:'';background:radial-gradient(red,red)}}",
    ),
    ("slop_gradient", "{} .copy{{background-image:url(x.png)}}"),
    ("slop_shadow", "{}{{box-shadow:inset 0 0 90px #f2755c}}"),
    ("slop_shadow", "{}{{filter:drop-shadow(0 0 9px #f2755c)}}"),
    ("slop_side_border", "{}{{border-left:12px solid var(--goiaba)}}"),
    ("slop_radius", "{} .copy{{border-radius:10px/80px}}"),
    ("slop_off_palette", "{} h2{{-webkit-text-stroke:2px #6366f1}}"),
    ("slop_off_palette", "{} h2{{text-decoration:underline #6366f1}}"),
    ("slop_font", "{} p{{font-family:Inter,sans-serif}}"),
    ("slop_heading_scale", "{} h2{{font-size:60px!important}}"),
    ("slop_margin", "{} .copy{{left:60px}}"),
    ("slop_margin", "{} .foot{{bottom:90px}}"),
]


# Scenario: Every visual rule fires
@pytest.mark.parametrize(("code", "css"), _SEEDED_CSS)
async def test_a_seeded_style_stops_the_export(
    tmp_path: Path, code: str, css: str
) -> None:
    found = await export_violations(_with_css(css.format(_THIRD)), tmp_path)
    by_code = {each.code: each for each in found}
    assert (by_code[code].slide_number, by_code[code].message) == (
        3,
        VISUAL_FIXES[code],
    )


_SEEDED_MARKUP = [
    ("slop_heading_count", "<h3>Outro título</h3>"),
    ("slop_text_card", '<i style="background:var(--etiqueta)"></i>'),
    ("slop_radius", '<svg><rect width="90" height="90" rx="40"/></svg>'),
    ("slop_gradient", f'<div class="grain">{_BUTTON}</div>'),
    (
        "slop_gradient",
        _SVG_PAINT.format("linearGradient", "feTurbulence", "url(#g)", "none"),
    ),
    (
        "slop_gradient_orb",
        _SVG_PAINT.format("radialGradient", "feTurbulence", "url(#g)", "none"),
    ),
    (
        "slop_shadow",
        _SVG_PAINT.format("linearGradient", "feDropShadow", "none", "url(#s)"),
    ),
    (
        "slop_blur",
        _SVG_PAINT.format("linearGradient", "feGaussianBlur", "none", "url(#s)"),
    ),
]


# Scenario: Every visual rule fires
@pytest.mark.parametrize(("code", "markup"), _SEEDED_MARKUP)
async def test_seeded_markup_stops_the_export(
    tmp_path: Path, code: str, markup: str
) -> None:
    found = await export_violations(_with_markup(markup), tmp_path)
    assert (code, 3) in {(each.code, each.slide_number) for each in found}


_SEEDED_DECKS = [
    ("slop_no_object", 3, r'(slide="3".*?<g data-art[^>]*>).*?(</g></svg>)', ""),
    ("slop_few_layouts", None, r'data-composition="()[a-z_]+()"', "tags"),
    ("slop_repeated_layout", 3, r'data-composition="()[a-z_]+()"', "tags"),
]


@pytest.mark.parametrize(("code", "slide", "pattern", "drawn"), _SEEDED_DECKS)
async def test_a_deck_without_variety_or_drawings_stops_the_export(
    tmp_path: Path, code: str, slide: int | None, pattern: str, drawn: str
) -> None:
    replaced = rf"\g<1>{drawn}\g<2>" if not drawn else f'data-composition="{drawn}"'
    page = re.sub(pattern, replaced, deck_page(reference_slides()), flags=re.DOTALL)
    found = await export_violations(page, tmp_path)
    assert (code, slide) in {(each.code, each.slide_number) for each in found}


def test_every_visual_rule_has_a_seeded_violation() -> None:
    seeded = {each[0] for each in (*_SEEDED_CSS, *_SEEDED_MARKUP, *_SEEDED_DECKS)}
    assert seeded == set(VISUAL_FIXES)
