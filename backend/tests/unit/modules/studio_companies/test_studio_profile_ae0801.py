"""The profile made from the answers of whoever set the studio up.

Gherkin: tests/features/companies_from_the_studio_ae0801.feature
"""

from __future__ import annotations

import itertools
import re

import pytest
from pydantic import ValidationError

from rag_backend.modules.business_profile import (
    BusinessProfile,
    VoiceMode,
    is_studio_key,
    new_studio_key,
)
from rag_backend.modules.business_profile.domain.references import (
    AvailableParts,
    missing_parts,
)
from rag_backend.modules.studio_companies.domain.answers import (
    Speaker,
    StudioAnswers,
)
from rag_backend.modules.studio_companies.domain.colors import contrast
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.studio_company import ANSWERS

_TONES = ("#ffffff", "#000000", "#ffff00", "#3b2f7d", "#ff9f68", "#808080", "#00ff00")
_READABLE = 4.5
_ANOTHER_TRADE = re.compile(r"segur(o|os|ad[oa])\b|susep|ap[óo]lice|pedro", re.I)


def _profile(**answers: object) -> BusinessProfile:
    given = StudioAnswers.model_validate({**ANSWERS, **answers})
    return studio_profile(new_studio_key(), given)


# Scenario: The profile is complete whatever the answers
@pytest.mark.parametrize(
    ("main", "accent"), itertools.product(_TONES, repeat=2), ids=str
)
def test_every_pair_of_colors_can_be_read(main: str, accent: str) -> None:
    profile = _profile(colors={"main": main, "accent": accent})
    palette, shades = profile.visual.palette, profile.visual.shades
    written = [
        (palette["mata"], palette["louca"]),
        (palette["mata"], palette["ceu"]),
        (palette["mata"], palette["etiqueta"]),
        (palette["mata"], palette["goiaba"]),
        (palette["mata"], palette["lapis"]),
        (shades["goiaba_texto"], palette["louca"]),
    ]

    assert missing_parts(profile, AvailableParts()) == []
    assert [pair for pair in written if contrast(*pair) < _READABLE] == []


# Scenario: The profile is complete whatever the answers
@pytest.mark.parametrize("handle", [None, "@padaria.do.ze", "padaria.do.ze"])
def test_the_instagram_name_may_be_missing(handle: str | None) -> None:
    identity = _profile(handle=handle).identity

    assert identity.handle == (handle and "padaria.do.ze")
    assert identity.creator_name == "Padaria do Zé"


# Scenario: No text of a company speaks of another trade
@pytest.mark.parametrize(
    ("speaker", "mode"),
    [(Speaker.COMPANY, VoiceMode.INSTITUTIONAL), (Speaker.PERSON, VoiceMode.PERSONAL)],
)
def test_the_profile_speaks_of_its_own_subject(speaker: str, mode: VoiceMode) -> None:
    profile = _profile(speaker=speaker)

    assert profile.identity.voice_mode is mode
    assert profile.editorial.audience == ANSWERS["audience"]
    assert ANSWERS["about"] in profile.model_dump_json()
    assert _ANOTHER_TRADE.findall(profile.model_dump_json()) == []
    assert not profile.publication.enabled


# Scenario: Answers that cannot be used
@pytest.mark.parametrize(
    "wrong",
    [
        {"speaker": "robot"},
        {"about": "a"},
        {"audience": "a" * 301},
        {"colors": {"main": "#fff", "accent": "#000000"}},
        {"name": "a" * 61},
    ],
)
def test_wrong_answers_are_refused(wrong: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        StudioAnswers.model_validate({**ANSWERS, **wrong})


def test_keys_are_made_by_the_server_and_recognised() -> None:
    keys = {new_studio_key() for _ in range(50)}

    assert len(keys) == 50
    assert all(is_studio_key(key) for key in keys)
    assert not any(map(is_studio_key, ("pedro", "c-abc", "C-aaaaaaaaaaaa", "all")))
