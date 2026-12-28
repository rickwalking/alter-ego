"""What a person chose for a text passes the slop gate of the exporter.

Needs the browser once per machine:
``uv run playwright install chromium-headless-shell``. No request leaves the machine.

Gherkin: tests/features/slide_fonts_ae0756.feature
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from rag_backend.domain.constants.slop_rules import (
    SLOP_COLOR,
    SLOP_FONT,
    SLOP_HEADING_SCALE,
)
from rag_backend.infrastructure.external import playwright_export
from tests.support.etiqueta_deck import (
    deck_page,
    export_deck,
    export_violations,
    reference_slides,
)
from tests.support.insurance_deployment import serve_insurance

pytestmark = pytest.mark.integration

_LARGEST = 8
_SMALLEST = -3


@pytest.fixture(autouse=True)
def _insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)
    monkeypatch.setattr(playwright_export, "load_chosen_fonts", AsyncMock())


def _page(style: Mapping[str, object], sizes: Mapping[str, int]) -> str:
    """The reference deck with ``style`` and ``sizes`` on its third slide."""
    slides = reference_slides()
    slides[2] = replace(
        slides[2],
        look={"texts": {"pt": {"heading": dict(style), "body": dict(style)}}},
        text_sizes={"pt": dict(sizes)},
    )
    return deck_page(slides)


# Scenario: What a person chose is not refused
@pytest.mark.parametrize(
    ("style", "sizes"),
    [
        ({"color": "#ff0000"}, {}),
        ({"family": "Lora"}, {}),
        ({}, {"body": _LARGEST}),
        ({}, {"heading": _SMALLEST}),
    ],
)
async def test_the_files_are_made(
    tmp_path: Path, style: dict[str, object], sizes: dict[str, int]
) -> None:
    page = _page(style, sizes)
    assert "<slide-text" in page
    assert len(await export_deck(page, tmp_path)) == 8


# Scenario: What a person chose is not refused
@pytest.mark.parametrize(
    ("css", "code"),
    [
        ("color:#ff0000", SLOP_COLOR),
        ("font-family:Lora", SLOP_FONT),
        ("font-size:60px!important", SLOP_HEADING_SCALE),
    ],
)
async def test_the_template_may_not(tmp_path: Path, css: str, code: str) -> None:
    page = deck_page(reference_slides()).replace(
        "</style>\n</head>", f"h2{{{css}}}</style></head>"
    )
    found = await export_violations(page, tmp_path)
    assert (code, 3) in {(each.code, each.slide_number) for each in found}
