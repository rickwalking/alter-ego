"""The slide templates: those of a business profile, and the design families."""

from typing import Literal, get_args

TEMPLATE_NEON_SHELL = "neon_shell"
TEMPLATE_ETIQUETA = "etiqueta"
TEMPLATE_CARTAZ_DE_FEIRA = "cartaz_de_feira"
TEMPLATE_PAREDE_DE_NUMEROS = "parede_de_numeros"
TEMPLATE_LEGENDA_DE_FILME = "legenda_de_filme"
TEMPLATE_ECO = "eco"

DesignFamily = Literal[
    "cartaz_de_feira", "parede_de_numeros", "legenda_de_filme", "eco"
]
FAMILY_TEMPLATES: frozenset[str] = frozenset(get_args(DesignFamily))
"""The design families a person picks for one carousel, of any studio."""

VISUAL_TEMPLATE_CHARS = 40

ETIQUETA_ACCENT = "goiaba"
"""The colour of a palette that fills: a company's accent, as it was given."""

ETIQUETA_PALETTE: frozenset[str] = frozenset({
    ETIQUETA_ACCENT,
    "mata",
    "ceu",
    "louca",
    "etiqueta",
    "lapis",
})
ETIQUETA_SHADES: frozenset[str] = frozenset({
    "goiaba_funda",
    "goiaba_texto",
    "mata_clara",
    "ceu_fundo",
    "lapis_fundo",
})
ETIQUETA_TYPE_FAMILY = "Gabarito"
ETIQUETA_HAND_FAMILY = "Gochi Hand"

__all__ = [
    "ETIQUETA_ACCENT",
    "ETIQUETA_HAND_FAMILY",
    "ETIQUETA_PALETTE",
    "ETIQUETA_SHADES",
    "ETIQUETA_TYPE_FAMILY",
    "FAMILY_TEMPLATES",
    "TEMPLATE_CARTAZ_DE_FEIRA",
    "TEMPLATE_ECO",
    "TEMPLATE_ETIQUETA",
    "TEMPLATE_LEGENDA_DE_FILME",
    "TEMPLATE_NEON_SHELL",
    "TEMPLATE_PAREDE_DE_NUMEROS",
    "VISUAL_TEMPLATE_CHARS",
    "DesignFamily",
]
