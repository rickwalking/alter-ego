"""Whether a written scene may be used for the next automatic cover.

Two texts look alike when they share at least half of the shorter one's words
(accents, case and short words ignored), so "jaqueta preta" repeats "jaqueta
preta de couro". The comparison is about words, not meaning: the prompt asks
the model for the difference and this check catches a plain repetition. The
same measure tells whether the brief names the clothes of the scene, so a
brief never dresses the person in something else. The person check is a word
list as well, behind a prompt that forbids it, and so is the clothes check: see
``domain/constants/cover_clothes.py`` for what it takes as a garment.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from rag_backend.domain.constants.cover_clothes import (
    BLACK_JACKET_PATTERN,
    DRESSED_IN_PATTERN,
    FIELD_GARMENTS_PATTERN,
    NOT_GARMENTS_PATTERN,
    OTHER_GARMENTS_PATTERN,
    TOPS_PATTERN,
    WORN_GARMENTS_PATTERN,
)
from rag_backend.domain.constants.cover_scene import (
    ALIKE_IGNORED_WORDS,
    ALIKE_SHARE,
    ALIKE_WORD_MIN_LEN,
    NAME_PARTICLES,
    NAME_WORD_MIN_LEN,
    PERSON_PATTERN,
)
from rag_backend.domain.models.cover_scene import CoverScene

_PERSON = re.compile(PERSON_PATTERN)
_WORD = re.compile(r"\w+")
_TOPS = re.compile(TOPS_PATTERN)
_DRESSED_IN = re.compile(DRESSED_IN_PATTERN)
_NOT_GARMENTS = re.compile(f"{DRESSED_IN_PATTERN}|{NOT_GARMENTS_PATTERN}")
_REFUSED_IN_FIELD = re.compile(
    f"{OTHER_GARMENTS_PATTERN}|{FIELD_GARMENTS_PATTERN}|{BLACK_JACKET_PATTERN}"
)
_REFUSED_IN_TEXT = re.compile(
    f"{OTHER_GARMENTS_PATTERN}|{WORN_GARMENTS_PATTERN}|{BLACK_JACKET_PATTERN}"
)


def _plain(text: str) -> str:
    """``text`` in lower case, without accents."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _words(text: str) -> set[str]:
    return {
        word
        for word in _WORD.findall(_plain(text))
        if len(word) >= ALIKE_WORD_MIN_LEN and word not in ALIKE_IGNORED_WORDS
    }


def looks_alike(one: str, other: str) -> bool:
    """Whether the texts share at least half of the shorter one's words."""
    first, second = _words(one), _words(other)
    if not first or not second:
        return False
    shared = len(first & second)
    return shared / min(len(first), len(second)) >= ALIKE_SHARE


def _names(text: str, choice: str) -> bool:
    """Whether ``text`` has at least half of the words of ``choice``."""
    wanted = _words(choice)
    return len(wanted & _words(text)) >= ALIKE_SHARE * len(wanted)


def describes_person(text: str, name: str) -> bool:
    """Whether ``text`` names the person or describes their age, body or ethnicity."""
    plain = _plain(text)
    if _PERSON.search(plain):
        return True
    names = {
        word
        for word in _WORD.findall(_plain(name))
        if len(word) >= NAME_WORD_MIN_LEN and word not in NAME_PARTICLES
    }
    return not names.isdisjoint(_WORD.findall(plain))


def usual_wardrobe(wardrobe: str) -> bool:
    """Whether the clothes field names a usual garment and no other kind."""
    plain = _plain(wardrobe)
    if not _TOPS.search(plain):
        return False
    return not _REFUSED_IN_FIELD.search(_DRESSED_IN.sub(" ", plain))


def names_other_clothes(text: str) -> bool:
    """Whether a free text names a garment outside the usual kinds."""
    return bool(_REFUSED_IN_TEXT.search(_NOT_GARMENTS.sub(" ", _plain(text))))


@dataclass(frozen=True, kw_only=True)
class SceneRules:
    """The scenes to stay away from and the owner's name."""

    latest: tuple[CoverScene, ...] = ()
    owner_name: str = ""

    def allows(self, scene: CoverScene) -> bool:
        """Usual and new clothes, new pose and place, nothing about the person."""
        if describes_person(f"{scene.direction()}\n{scene.angle}", self.owner_name):
            return False
        if not usual_wardrobe(scene.wardrobe):
            return False
        if names_other_clothes(f"{scene.prompt}\n{scene.pose}"):
            return False
        if not _names(scene.prompt, scene.wardrobe):
            return False
        return not any(self._repeats(scene, earlier) for earlier in self.latest)

    @staticmethod
    def _repeats(scene: CoverScene, earlier: CoverScene) -> bool:
        return (
            looks_alike(scene.wardrobe, earlier.wardrobe)
            or looks_alike(scene.pose, earlier.pose)
            or looks_alike(scene.location, earlier.location)
        )


__all__ = [
    "SceneRules",
    "describes_person",
    "looks_alike",
    "names_other_clothes",
    "usual_wardrobe",
]
