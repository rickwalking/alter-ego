"""Limits and contract strings of an automatic cover's photos and scene.

The scene is written in the cover's background task by the "Mais ideias"
service: ``IDEA_ATTEMPTS`` calls of at most ``SCENE_TIMEOUT_SECONDS`` each, so
the run never waits and the bridge job starts at most two minutes later. That is
no more than ``COVER_GENERATION_GRACE_SECONDS``, so a generation that has not
started keeps the whole bridge time before it counts as stale.
Each call asks for ``SCENE_IDEA_COUNT`` ideas, one of which is used: the fast
model needed about a minute for six and up to 27 seconds for two.
``PHOTO_HISTORY_COVERS`` bounds the generations read for the photo rotation: a
full turn of the largest library (100 photos, three per cover) is 34 covers.
"""

from __future__ import annotations

TABLE_COVER_SCENES: str = "carousel_cover_scenes"

SCENE_FIELD_MIN_LEN: int = 3
SCENE_FIELD_MAX_LEN: int = 160
SCENE_IDEA_COUNT: int = 2
SCENE_TIMEOUT_SECONDS: float = 60.0
LATEST_SCENES: int = 5
PHOTO_HISTORY_COVERS: int = 300

ALIKE_WORD_MIN_LEN: int = 3
ALIKE_SHARE: float = 0.5
ALIKE_IGNORED_WORDS: frozenset[str] = frozenset({
    *("com", "uma", "uns", "umas", "dos", "das", "num", "numa", "nos", "nas"),
    *("pela", "pelo", "para", "por", "sob", "sobre", "seu", "sua", "que"),
    *("the", "and", "with", "from", "into", "over", "under", "his", "her"),
})

NAME_WORD_MIN_LEN: int = 2
NAME_PARTICLES: frozenset[str] = frozenset({
    "de",
    "da",
    "do",
    "das",
    "dos",
    "di",
    "du",
    "del",
    "la",
    "le",
    "van",
    "von",
    "e",
})
_PERSON_NOUNS = (
    r"(?:homem|mulher|rapaz|moca|senhora?|autora?|pessoa|garot[oa]|menin[oa]"
    r"|man|woman|person|author|guy|boy|girl)"
)
_PERSON_ADJECTIVES = (
    r"(?:alt[oa]|baix[oa]|forte|magr|gord|branc|negr|pret|moren|loir|ruiv|velh"
    r"|madur|calv|careca|barbud|grisalh|bonit"
    r"|tall|short|thin|fat|strong|black|white|brown|blond|old|bald|bearded|handsome"
    r"|beautiful)"
)
PERSON_PATTERN: str = (
    r"\b\d{1,3}\s*(?:anos|years?)\b"
    r"|\b(?:jove(?:m|ns)|idos[oa]s?|meia[- ]idade|young|elderly|middle[- ]aged)\b"
    r"|\b(?:quarentao|cinquentao|grisalh[oa]s?|carecas?|calv[oa]|barbud[oa])\b"
    r"|\b(?:magr[oa]|gord[oa]|musculos[oa]|atletic[oa]|corpulent[oa]|robust[oa])s?\b"
    r"|\b(?:slim|skinny|overweight|muscular|athletic|bald|bearded|grey-haired)\b"
    r"|\b(?:estatura|porte fisico|barba|beard|cabelos?|hair)\b"
    r"|\b(?:pele|skin|etnia|ethnicity|asiatic[oa]s?|asian|african[oa]?s?)\b"
    r"|\b(?:caucasian[oa]?|latin[oa]|hispanic|indigena|mulat[oa]|pard[oa])s?\b"
    rf"|\b{_PERSON_NOUNS}\s+(?:muito\s+|mais\s+|very\s+)?{_PERSON_ADJECTIVES}"
    r"|\b(?:tall|short|thin|fat|strong|black|white|brown|blond|old|handsome|beautiful)"
    rf"\s+{_PERSON_NOUNS}\b"
)

PROMPT_COVER_SCENE_VERSION: str = "v5"
PROMPT_COVER_SCENE_EDIT_VERSION: str = "v2"
TRACE_PHASE_COVER_SCENE: str = "cover_scene"
TRACE_AGENT_COVER_SCENE: str = "cover_scene"

LOG_COVER_SCENE: str = "cover_scene"
LOG_COVER_SCENE_WRITTEN: str = "written"
LOG_COVER_SCENE_FALLBACK: str = "title_used"
LOG_COVER_SCENE_FAILED: str = "failed"

__all__ = [
    "ALIKE_IGNORED_WORDS",
    "ALIKE_SHARE",
    "ALIKE_WORD_MIN_LEN",
    "LATEST_SCENES",
    "LOG_COVER_SCENE",
    "LOG_COVER_SCENE_FAILED",
    "LOG_COVER_SCENE_FALLBACK",
    "LOG_COVER_SCENE_WRITTEN",
    "NAME_PARTICLES",
    "NAME_WORD_MIN_LEN",
    "PERSON_PATTERN",
    "PHOTO_HISTORY_COVERS",
    "PROMPT_COVER_SCENE_EDIT_VERSION",
    "PROMPT_COVER_SCENE_VERSION",
    "SCENE_FIELD_MAX_LEN",
    "SCENE_FIELD_MIN_LEN",
    "SCENE_IDEA_COUNT",
    "SCENE_TIMEOUT_SECONDS",
    "TABLE_COVER_SCENES",
    "TRACE_AGENT_COVER_SCENE",
    "TRACE_PHASE_COVER_SCENE",
]
