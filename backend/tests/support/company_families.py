"""Carousels of companies drawn by a design family, from a profile of any colours."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import yaml

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import BusinessProfile
from rag_backend.modules.business_profile.application.carousel_profile import (
    drawn_anew,
)
from rag_backend.modules.business_profile.domain.snapshot import freeze
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    PROFILES_DIR,
)
from tests.support.family_deck import DeckCase, family_deck, family_project
from tests.support.served_companies import TEST_COMPANY

_NAMES = ("goiaba", "mata", "ceu", "louca", "etiqueta", "lapis")
_COLORS = {
    "coral": ("#f2755c", "#12332b", "#bcdceb", "#eef1ea", "#fcfdf8", "#f2c53d"),
    "navy": ("#ff7a00", "#10244f", "#c8cfdf", "#eff1f5", "#fafbfc", "#f8a624"),
    "light": ("#ffe9f0", "#d9c7e8", "#e8f4ff", "#fffdf5", "#ffffff", "#fff6c2"),
    "dark": ("#1c1030", "#05060a", "#10202a", "#22160c", "#2a2a33", "#331018"),
    "saturated": ("#ff00ff", "#0000ff", "#00ffff", "#00ff00", "#ffff00", "#ff0000"),
    "grey": ("#777777", "#222222", "#cccccc", "#eeeeee", "#ffffff", "#999999"),
    "one": ("#e30613",) * 6,
}
PALETTES = tuple(_COLORS)
"""Companies whose colours have nothing in common, by a name for the test."""

LONG_NAME = "Associação dos Pequenos Produtores de Mandioca do Alto Vale"
MARK_FILE = "images/seguros-de-vida-mark.svg"
MARK_SOURCE = (
    Path(__file__).resolve().parents[3] / "frontend/public/seguros-de-vida-mark.svg"
)


def company_profile(colors: str = "coral", **identity: object) -> BusinessProfile:
    """The profile of a company with ``colors``, and other ``identity`` values."""
    file = PROFILES_DIR / f"{TEST_COMPANY}.yaml"
    document = yaml.safe_load(file.read_text(encoding="utf-8"))
    document["identity"] |= identity
    document["visual"]["palette"] = dict(zip(_NAMES, _COLORS[colors], strict=True))
    document["visual"]["shades"] = {}
    return BusinessProfile.model_validate(document)


def with_notice(profile: BusinessProfile, text: str | None) -> BusinessProfile:
    """``profile`` with another notice for the last slide, or without one."""
    data = profile.model_dump(mode="json")
    data["gates"]["footer_disclaimer"] = text and {"pt": text, "en": text}
    return BusinessProfile.model_validate(data)


def company_project(
    family: str | None, profile: BusinessProfile, **fields: object
) -> CarouselProject:
    """A new carousel stored with ``profile``; the company has to be served."""
    values = {
        "creator_name": None,
        "creator_handle": None,
        "creator_avatar_url": None,
        "content_mode": "educational",
        "business_profile_key": profile.key,
        "business_profile_snapshot": freeze(drawn_anew(profile)),
        "visual_template": family,
    }
    return replace(family_project(""), **(values | fields))


def draw_company(
    project: CarouselProject, case: DeckCase, *, editing: bool = False
) -> str:
    """The page of ``project`` with the slides of ``case``."""
    return run_design(
        replace(project, language=case.language),
        family_deck(case),
        template=CarouselTemplateBuilder(),
        language=case.language,
        editing=editing,
    )


__all__ = [
    "LONG_NAME",
    "MARK_FILE",
    "MARK_SOURCE",
    "PALETTES",
    "company_profile",
    "company_project",
    "draw_company",
    "with_notice",
]
