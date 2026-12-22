"""Find one owner's identity in text produced for another profile.

Hyphens, dots, spaces, accents and case are ignored, so ``@Pedro Marins.AI`` and
``pedromarins.ai`` are the same finding.
"""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class IdentityMarker:
    """One thing that identifies the owner: a kind and its text."""

    kind: str
    text: str


PEDRO_IDENTITY: tuple[IdentityMarker, ...] = (
    IdentityMarker("name", "Pedro Marins"),
    IdentityMarker("site", "marinssolutions.com"),
    IdentityMarker("tagline", "eu traduzo IA em decisões reais"),
    IdentityMarker("tagline", "I turn AI into real decisions"),
    IdentityMarker("avatar", "about-pedro.jpg"),
    IdentityMarker("voice", "Pedro's Professional Voice"),
)


def _squash(text: str) -> str:
    plain = unicodedata.normalize("NFKD", html.unescape(text).lower())
    return _NON_ALNUM.sub("", plain)


def find_identity(
    text: str, markers: tuple[IdentityMarker, ...] = PEDRO_IDENTITY
) -> list[IdentityMarker]:
    """The markers present in ``text``, in marker order."""
    squashed = _squash(text)
    return [marker for marker in markers if _squash(marker.text) in squashed]


__all__ = ["PEDRO_IDENTITY", "IdentityMarker", "find_identity"]
