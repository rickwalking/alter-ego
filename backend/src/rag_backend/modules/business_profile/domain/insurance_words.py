"""Whether a text clearly speaks of selling insurance.

Used only to ask a company again that said it sells none. Deterministic, so the same
words always ask the same. ``seguro`` also means safe, so alone it says nothing.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

_KINDS = (
    r"(?:vida|autom[óo]ve(?:l|is)|autos?|carros?|motos?|residencia(?:l|is)|viagem"
    r"|sa[úu]de|empresaria(?:l|is)|patrimonia(?:l|is)|fiança|garantia|rural|prestamista"
    r"|acidentes|celular|pet|responsabilidade)"
)
_SPEAKS = re.compile(
    "|".join((
        r"\bcorretor(?:a|as|es)? de seguros?\b",
        r"\bseguradoras?\b",
        r"\bap[óo]lices?\b",
        rf"\bseguros? (?:de |do |para |contra )?{_KINDS}\b",
        r"\b(?:vend|contrat|cot|simul|ofere[cç])\w* (?:(?:o|um|seu|meu|nossos?) )?"
        r"seguros?\b",
        r"\b(?:corretagem|cotaç(?:ão|ões)|venda|mercado|ramo) de seguros?\b",
        r"\binsurance\b",
        r"\binsurers?\b",
    )),
    re.IGNORECASE,
)
_NAMED = re.compile(r"\bseguros\b", re.IGNORECASE)


def speaks_of_insurance(texts: Iterable[str]) -> bool:
    """Whether one of the texts does."""
    return any(_SPEAKS.search(" ".join(text.split())) for text in texts)


def is_named_for_insurance(name: str) -> bool:
    """Whether a company's name has the word its trade is known by."""
    return _NAMED.search(name) is not None or speaks_of_insurance((name,))


__all__ = ["is_named_for_insurance", "speaks_of_insurance"]
