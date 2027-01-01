"""The design families a carousel can be drawn with, by name.

A new family is one folder beside this file and one line here; see
``docs/guides/slide-design-families.md``.
"""

from __future__ import annotations

from rag_backend.application.services.carousel_template.families.brand import (
    brand_of,
)
from rag_backend.application.services.carousel_template.families.contract import (
    SlideFamily,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_profile

from .a_rua_abre import A_RUA_ABRE
from .cartaz_de_feira import CARTAZ_DE_FEIRA
from .eco import ECO
from .legenda_de_filme import LEGENDA_DE_FILME
from .o_vale_acende import O_VALE_ACENDE
from .parede_de_numeros import PAREDE_DE_NUMEROS

FAMILIES: dict[str, SlideFamily] = {
    family.name: family
    for family in (
        CARTAZ_DE_FEIRA,
        PAREDE_DE_NUMEROS,
        LEGENDA_DE_FILME,
        O_VALE_ACENDE,
        A_RUA_ABRE,
        ECO,
    )
}


def family_of(project: CarouselProject) -> SlideFamily | None:
    """The family chosen for ``project``; None draws it with its studio's template."""
    if project.visual_template is None:
        return None
    return FAMILIES[project.visual_template]


def drawn_template(project: CarouselProject) -> str:
    """The template that draws ``project``: its family, else its studio's."""
    return project.visual_template or carousel_profile(project).visual.template


def drawn_colors(family: SlideFamily, project: CarouselProject) -> tuple[str, ...]:
    """The colours on the slides: the company's where it has any, else the family's."""
    brand = brand_of(project)
    if brand is None:
        return family.palette
    found = family.tones(brand).values()
    return tuple(dict.fromkeys(each for each in found if each.startswith("#")))


__all__ = ["FAMILIES", "drawn_colors", "drawn_template", "family_of"]
