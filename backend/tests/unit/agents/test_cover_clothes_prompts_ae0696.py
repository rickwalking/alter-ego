"""The clothes rule in the prompts of a scene and of "Mais ideias".

Feature: Covers keep to the author's usual kinds of clothes
(tests/features/cover_clothes_ae0696.feature).
"""

from __future__ import annotations

import pytest

from rag_backend.agents.cover_prompt_prompts import (
    cover_ideas_prompts,
    cover_scene_prompt,
)
from rag_backend.domain.constants.cover_prompt_ideas import IdeaLocale
from tests.unit.application.test_cover_scene_ae0689 import BLACK_JACKET

_RENDERERS = (cover_scene_prompt((BLACK_JACKET,)), *cover_ideas_prompts())


@pytest.mark.parametrize("call", range(len(_RENDERERS)))
def test_the_kinds_of_clothes_are_named(call: int) -> None:
    """Scenario: The prompts name the kinds of clothes."""
    prompt = " ".join(_RENDERERS[call]("IA", "none", IdeaLocale.PT).split())

    assert (
        "only of these everyday kinds: a shirt, a t-shirt, a polo shirt, a knit "
        "sweater, a hoodie or sweatshirt, an overshirt, a coat, a raincoat, or a jacket"
    ) in prompt
    assert "not black" in prompt
    assert "trousers, jeans or, where the place suits it, shorts" in prompt
    assert (
        "Never a dress, skirt, gown, blouse, costume, uniform or swimwear"
    ) in prompt


def test_the_scene_keeps_its_variety_rules() -> None:
    """Scenario: The prompts name the kinds of clothes."""
    prompt = " ".join(_RENDERERS[0]("IA", "none", IdeaLocale.PT).split())

    assert "a different garment in a different colour" in prompt
    assert "every idea has its own clothes, with the garment, its colour" in prompt
    assert "every idea has its own location" in prompt
    assert "- clothes: jaqueta preta de couro" in prompt
