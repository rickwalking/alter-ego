"""Whether the title of a point is cut in half, its rest pushed into the text.

A title never ends on a connector ("Comece com dois ou", "Dê atenção à"): the set has
prepositions and articles because a title cut by its number of words ends on them. Only
a lowercase one counts ("Plano A" is a label), and a number is a word too ("Inaugurada
em 1750" is whole).

A title may end on a verb like "pode" ("O que você pode"), so that one is a cut only when
the text goes on with the verb it needs ("Mexer demais pode" / "Ser um dos vilões").
"""

from __future__ import annotations

import re

from rag_backend.application.services.carousel.copy_hygiene_text import (
    WORD_PATTERN,
    plain_text,
)

_TITLE_CONNECTORS: frozenset[str] = frozenset({
    "ou",
    "e",
    "de",
    "com",
    "or",
    "and",
    "of",
    "with",
    "a",
    "o",
    "as",
    "os",
    "um",
    "uma",
    "da",
    "do",
    "das",
    "dos",
    "em",
    "no",
    "na",
    "nos",
    "nas",
    "para",
    "por",
    "sem",
    "que",
    "the",
    "an",
    "to",
    "for",
    "in",
    "on",
    "at",
    "by",
    "from",
    "that",
    "à",
    "às",
    "ao",
    "aos",
    "pela",
    "pelas",
    "pelo",
    "pelos",
    "num",
    "numa",
    "entre",
    "into",
    "onto",
})
_HELPING_VERBS: frozenset[str] = frozenset({
    "pode",
    "podem",
    "deve",
    "devem",
    "vai",
    "vão",
    "can",
    "could",
    "may",
    "might",
    "must",
    "should",
    "will",
})
_VERB_FIRST = re.compile(
    r"(?:[^\W\d_]+(?:ar|er|ir)|pôr|be|being|have|having|become|becoming|make|making"
    r"|cause|causing|lead|leading)(?![^\W_])",
    re.IGNORECASE,
)


def item_split_detail(title: str, body: str = "") -> str:
    """What the title of a point is cut on, or "" when it is whole."""
    words = WORD_PATTERN.findall(plain_text(title))
    last = words[-1] if words else ""
    goes_on = last in _HELPING_VERBS and _VERB_FIRST.match(plain_text(body).strip())
    return f'title ends on "{last}"' if last in _TITLE_CONNECTORS or goes_on else ""


__all__ = ["item_split_detail"]
