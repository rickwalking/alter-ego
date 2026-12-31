"""The pages the editor's browser test opens, exactly as the backend draws them.

One for every design family, for the personal studio and for a company set up through an
invitation. The drawings themselves are left out: the test reads the colours of texts.

Write them again after a change to a design, from ``backend``:

    uv run python -m tests.support.editor_pages
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from rag_backend.application.services.carousel_template.families.registry import (
    FAMILIES,
)
from rag_backend.application.services.carousel_template.identity import (
    slide_identity,
)
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.company_families import company_project, draw_company
from tests.support.family_deck import DeckCase, family_project
from tests.support.served_companies import serve_companies
from tests.support.studio_company import ANSWERS

PAGES_DIR = Path(__file__).resolve().parents[3] / "frontend/tests/e2e/fixtures/editor"
INVITED_KEY = "c-aaaaaaaaaaaa"
_SITE = "exemplo.com.br"
_COLORS = {"main": "#4a1942", "accent": "#ff9f1c"}
_DRAWING = re.compile(r"<svg\b.*?</svg>", re.DOTALL)
_SLIDES, _ITEMS = 9, 4
_LISTS = {
    "summary_points": ("title", "body"),
    "features": ("title", "body"),
    "stats": ("value", "label"),
}
_PATHS = (
    "heading",
    "body",
    "closing_line",
    "insight.quote",
    "insight.name",
    *(
        f"{name}[{at}].{part}"
        for name, parts in _LISTS.items()
        for at in range(_ITEMS)
        for part in parts
    ),
)
_CASE = DeckCase("pt", pictures=False, sizes=[dict.fromkeys(_PATHS, 0)] * _SLIDES)
"""A size step for every text, which is how the editor has each of them marked."""


def editor_pages() -> Iterator[tuple[str, str]]:
    """The name of each file and its page; the invited company has to be served."""
    answers = StudioAnswers.model_validate({**ANSWERS, "colors": _COLORS})
    profile = studio_profile(INVITED_KEY, answers)
    for family in FAMILIES:
        for owner, project in (
            ("personal", family_project(family)),
            ("invited", company_project(family, profile)),
        ):
            page = draw_company(project, _CASE, editing=True)
            page = page.replace(slide_identity(project).website or _SITE, _SITE)
            yield f"{family}-{owner}.html", _DRAWING.sub("", page) + "\n"


def main() -> None:
    """Write every page."""
    with pytest.MonkeyPatch.context() as patch:
        serve_companies(patch, INVITED_KEY)
        PAGES_DIR.mkdir(parents=True, exist_ok=True)
        for name, page in editor_pages():
            (PAGES_DIR / name).write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
