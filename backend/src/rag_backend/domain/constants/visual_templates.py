"""The slide templates a business profile can select."""

TEMPLATE_NEON_SHELL = "neon_shell"
TEMPLATE_ETIQUETA = "etiqueta"

ETIQUETA_PALETTE: frozenset[str] = frozenset({
    "goiaba",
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
    "ETIQUETA_HAND_FAMILY",
    "ETIQUETA_PALETTE",
    "ETIQUETA_SHADES",
    "ETIQUETA_TYPE_FAMILY",
    "TEMPLATE_ETIQUETA",
    "TEMPLATE_NEON_SHELL",
]
