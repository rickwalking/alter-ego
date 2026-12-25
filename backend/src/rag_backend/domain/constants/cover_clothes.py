"""Which garments a cover's scene may name, as patterns over plain text.

Plain text is lower case without accents, in Portuguese or English. The rule has
two halves. The clothes field must name a garment of ``TOPS_PATTERN`` (everyday
tops and layers), so a garment nobody listed does not pass on its own. No text may
name one of ``OTHER_GARMENTS_PATTERN``, whole words only.

Some words are a garment or something else ("vestido com uma camisa", "saia da
tela", "luz uniforme"). ``NOT_GARMENTS_PATTERN`` are the harmless phrases, removed
before the search in a free text. ``FIELD_GARMENTS_PATTERN`` are the words too
ambiguous for a free text: they count in the clothes field, and in a free text
only as ``WORN_GARMENTS_PATTERN`` describes. A doubtful text is refused, because a
refused idea costs little: the next one is taken.
"""

from __future__ import annotations

TOPS_PATTERN: str = (
    r"\b(?:camisas?|camisetas?|polos?|sueter(?:es)?|pulover(?:es)?|cardigas?"
    r"|(?<!de )molet(?:om|ons)|blus(?:ao|oes)|sobrecamisas?|jaquetas?|blazers?|bomber"
    r"|casacos?|sobretudos?|capas? de chuva|parkas?|corta-vento|anoraques?"
    r"|(?:over|sweat|t)?shirts?|tees?|sweaters?|jumpers?|pullovers?|cardigans?"
    r"|hoodies?|(?:rain|over)?coats?|jackets?|windbreakers?|anoraks?)\b"
)

_NOT_A_DRESS_SHIRT = r"(?!\s+(?:shirts?|shoes?|boots?|pants|trousers|code)\b)"
OTHER_GARMENTS_PATTERN: str = (
    r"\b(?:vestid(?:os?|inhos?|oes|ao)|(?:minis?)?saias?|blus(?:as?|inhas?)"
    r"|camisol(?:a|as|ao|oes)|macac(?:ao|oes)|macaquinhos?|tunicas?|[qk]uimonos?"
    r"|roup(?:ao|oes)|pijamas?|jalecos?|fardas?|fardad[oa]s?|uniformizad[oa]s?"
    r"|fantasiad[oa]s?|espartilhos?|coletes?|casacas?|sungas?|biquinis?"
    r"|(?:roupas?|trajes?|calc(?:ao|oes)|shorts?|bermudas?) de banho"
    r"|trajes? (?:de (?:festa|gala)|tipicos?)|roupas? intimas?|sem camis(?:a|eta)"
    rf"|(?:sun|mini|maxi|shirt|night|ball)?dress(?:es)?{_NOT_A_DRESS_SHIRT}"
    r"|(?:mini)?skirts?|(?:night|ball)?gowns?|blouses?|costumes?|jumpsuits?|rompers?"
    r"|playsuits?|catsuits?|bodysuits?|leotards?|overalls|dungarees|corsets?|tunics?"
    r"|kimonos?|kilts?|saris?|sarongs?|togas?|(?:bath)?robes?|pyjamas|pajamas"
    r"|vests?|waistcoats?|tuxedos?|lab coats?|scrubs|(?:crop(?:ped)?|tank) tops?"
    r"|swim(?:suits?|wear)|swim(?:ming)? (?:trunks|shorts|suits?|costumes?)"
    r"|bathing suits?|bikinis?|lingerie|underwear|shirtless)\b"
)

FIELD_GARMENTS_PATTERN: str = (
    r"\b(?:uniform(?:es?|s)?|fantasias?|ternos?|suits?|smokings?|regatas?|batas?"
    r"|becas?|jardineiras?|maios?|cropped)\b"
)
WORN_GARMENTS_PATTERN: str = (
    r"\b(?:vestindo|usando|veste|usa|trajando|de|com)\s+(?:(?:um|uma|seu|sua|o|a)\s+)?"
    r"(?:uniformes?|ternos?|regatas?)\b"
    r"|\b(?:vestindo|usando|veste|usa|trajando)\s+(?:uma\s+)?(?:fantasias?|batas?|becas?|maios?)\b"
    r"|\b(?:in|wearing)\s+(?:(?:an?|the|his|her|their)\s+)?(?:[\w-]+\s+)?"
    r"(?:uniforms?|suits?)\b"
    r"(?!\s+(?:light|lighting|background|backdrop|colou?rs?|tones?|rows?|gr[ae]y)\b)"
)

_DETERMINER = r"(?:uma?|uns|umas|a|sua|seu)"
_SHIRTS = r"(?:camisas?|camisetas?|polos?|sueter(?:es)?|pulover(?:es)?|molet(?:om|ons))"
DRESSED_IN_PATTERN: str = (
    r"(?<!\bum )(?<!\bo )(?<!\bseu )(?<!\bde )(?<!\bdo )(?<!\bno )(?<!\bcom )"
    rf"\bvestidos?\s+(?:com(?:\s+{_DETERMINER})?|em\s+{_DETERMINER}|numa?)\s+{_SHIRTS}\b"
    r"(?![^.,;\n]*\bpor (?:baixo|cima)\b)"
)
NOT_GARMENTS_PATTERN: str = (
    r"\b(?:que|nao)\s+saias?\b"
    r"|(?<!\buma )(?<!\bde )(?<!\bcom )(?<!\ba )\bsaia\s+(?:d[ao]s?|pel[ao]s?|para)\b"
    r"|\b(?:de|como) costume\b"
)

_BLACK_JACKET_STOP = (
    r"(?!(?:com|e|sobre|sob|por|na|no|num|numa|que|nao|calcas?|camisas?|camisetas?"
    r"|and|with|over|under|on|in|by|shirts?|trousers|pants)\b)"
)
BLACK_JACKET_PATTERN: str = (
    rf"\b(?:jaquetas?|blazers?|bombers?)(?:\s+{_BLACK_JACKET_STOP}[\w-]+){{0,4}}"
    r"\s+pret[oa]s?\b"
    rf"|(?<!non-)(?<!not )\bblack(?:\s+{_BLACK_JACKET_STOP}[\w-]+){{0,3}}"
    r"\s+(?:jackets?|blazers?|bombers?)\b"
    r"|\b(?:jackets?|blazers?)\s+in\s+black\b"
)

__all__ = [
    "BLACK_JACKET_PATTERN",
    "DRESSED_IN_PATTERN",
    "FIELD_GARMENTS_PATTERN",
    "NOT_GARMENTS_PATTERN",
    "OTHER_GARMENTS_PATTERN",
    "TOPS_PATTERN",
    "WORN_GARMENTS_PATTERN",
]
