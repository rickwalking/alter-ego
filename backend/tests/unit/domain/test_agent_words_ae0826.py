"""What an agent says is kept whole.

Gherkin: tests/features/replies_and_requests_ae0826.feature
"""

from __future__ import annotations

import pytest

from rag_backend.agents import picture_wish_reader
from rag_backend.domain.agent_words import SAID_MAX_CHARS, whole_words
from rag_backend.domain.constants.carousel_workflow import PHASE_IMAGES
from rag_backend.domain.round_answer import (
    RoundAnswer,
    RoundOutcome,
    answer_at,
    with_answer,
)

pytestmark = pytest.mark.unit

_LONG = " ".join(f"palavra{number}" for number in range(200))


# Scenario: A long answer is kept whole
def test_a_long_answer_is_kept_whole() -> None:
    assert len(_LONG) > 1_500
    answer = RoundAnswer(outcome=RoundOutcome.PARTLY, said=_LONG)
    assert answer_at(with_answer({}, PHASE_IMAGES, answer), PHASE_IMAGES)["said"] == (
        _LONG
    )


# Scenario: An answer beyond the limit ends after a whole word
@pytest.mark.parametrize(
    ("said", "longest", "kept"),
    [
        ("uma frase curta", 15, "uma frase curta"),
        ("uma frase curta", 14, "uma frase…"),
        ("uma frase, curta", 12, "uma frase…"),
        ("umapalavrasemfim", 6, "umapa…"),
    ],
)
def test_a_cut_ends_after_a_whole_word(said: str, longest: int, kept: str) -> None:
    assert whole_words(said, longest) == kept
    assert len(kept) <= longest


def test_the_limit_holds_for_every_agent() -> None:
    answer = RoundAnswer(outcome=RoundOutcome.CHANGED, said="muito " * 2_000)
    said = answer.as_payload()["said"]
    assert isinstance(said, str)
    assert len(said) <= SAID_MAX_CHARS
    assert said.endswith("muito…")
    assert not hasattr(picture_wish_reader, "SAID_MAX_CHARS")
