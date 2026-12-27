"""The designer reads which pictures a person wants.

Gherkin: tests/features/picture_scope_ae0747.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.carousel_editorial_orchestrator import (
    CarouselEditorialOrchestrator,
)
from rag_backend.agents.picture_wish_reader import (
    parse_picture_wish,
    read_picture_wish,
)
from rag_backend.domain.models.picture_wish import (
    MAX_PICTURE_WISH_CHARS,
    PictureWish,
    PictureWishToRead,
)

pytestmark = pytest.mark.unit

_REQUEST = PictureWishToRead(
    wish="no 3 um cadeado",
    slides={1: "Capa", 2: "", 3: "Senhas"},
    known={3: "sem texto"},
    scenes={1: "um\ngato", 3: "c" * 500},
    direction=("Cores escuras.", "Slide 2 com gente."),
)


def _parsed(**answer: object) -> PictureWish:
    return parse_picture_wish(json.dumps(answer), _REQUEST)


def test_a_wish_for_each_slide() -> None:
    entries = [
        {"slide": 3, "wish": " um\ncadeado "},
        {"slide": 9, "wish": "x"},
        {"slide": True, "wish": "x"},
        {"slide": 1, "wish": ""},
        {"slide": 2},
    ]
    assert _parsed(pictures=entries).pictures == {3: "um cadeado"}


# Scenario: Every picture changes only when all are meant
def test_all_but_the_ones_that_stay() -> None:
    read = _parsed(
        pictures=[{"slide": 3, "wish": "azul"}], others="mais luz", keep=[1, 7]
    )
    assert read.pictures == {2: "mais luz", 3: "azul"}


def test_a_picture_that_should_stay_is_never_drawn() -> None:
    assert not _parsed(pictures=[{"slide": 3, "wish": "azul"}], keep=[3]).pictures


# Scenario: An old wish goes to its slide
def test_misplaced_sentences_are_named_by_their_place() -> None:
    entries = [
        {"id": 2, "slides": [2, 8]},
        {"id": 1, "slides": [8]},
        {"id": 3, "slides": [1]},
        {"id": 1, "slides": "2"},
    ]
    assert _parsed(misplaced=entries).misplaced == {1: frozenset({2})}


def test_an_answer_with_nothing_asks_back() -> None:
    read = _parsed(pictures=None, said=" Qual slide? ", others=None, keep="3")
    assert read == PictureWish(said="Qual slide?")


def test_long_texts_are_cut() -> None:
    read = _parsed(pictures=[{"slide": 1, "wish": "a" * 900}])
    assert len(read.pictures[1]) == MAX_PICTURE_WISH_CHARS


@pytest.mark.parametrize("raw", ["no", "[1]", '{"pictures": 3}', '{"pictures": [3]}'])
def test_another_shape_is_refused(raw: str) -> None:
    with pytest.raises((TypeError, ValueError)):
        parse_picture_wish(raw, _REQUEST)


async def test_the_model_is_shown_the_carousel() -> None:
    llm = AsyncMock()
    llm.ainvoke.return_value = MagicMock(content='{"said": "?"}')
    assert await read_picture_wish(llm, _REQUEST) == PictureWish(said="?")
    prompt = str(llm.ainvoke.call_args.args[0][0].content)
    assert "1. Capa | um gato | -\n2. - | - | -\n" in prompt
    assert f"3. Senhas | {'c' * 400} | sem texto" in prompt
    assert "[1] Cores escuras.\n[2] Slide 2 com gente." in prompt
    assert "<wish>\nno 3 um cadeado\n</wish>" in prompt
    assert "ticked" not in prompt


# Scenario: The ticked slides decide
async def test_the_ticked_slides_are_told() -> None:
    llm = AsyncMock()
    llm.ainvoke.return_value = MagicMock(content="{}")
    maker = object.__new__(CarouselEditorialOrchestrator)
    maker._llm = llm
    request = PictureWishToRead(
        wish="x", slides={2: "", 3: ""}, chosen=frozenset({3, 2})
    )
    assert await maker.read_picture_wish(request) == PictureWish()
    prompt = str(llm.ainvoke.call_args.args[0][0].content)
    assert "only these are drawn again: 2, 3." in prompt
    assert "on a slide without a tick" in prompt
