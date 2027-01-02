"""What an agent of the team did with a person's feedback, told to that person.

One answer per step is kept in the carousel's state: the newest round only. ``notes`` is
how many of the step's notes the answer covers, so a decision without a new note is not
read as a wish that was already met.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from rag_backend.domain.agent_words import whole_words

STATE_FIELD_ROUND_ANSWERS = "round_answers"
_OUTCOME, _SAID, _NOTES = "outcome", "said", "notes"


class RoundOutcome(StrEnum):
    """What came of a round.

    ``QUESTION``: the agent needs to know more. ``OFF_TOPIC``: nothing about the topic
    was found, or the topic is not what the studio's sources are about.
    """

    CHANGED = "changed"
    PARTLY = "partly"
    UNCHANGED = "unchanged"
    QUESTION = "question"
    OFF_TOPIC = "off_topic"


@dataclass(frozen=True, kw_only=True)
class RoundAnswer:
    """One answer: counted facts, and the agent's own words when it has any.

    ``slides`` are the ones that changed, ``stayed`` the ones the person named and that
    did not, ``unknown`` the numbers they named that no slide has; ``added`` and
    ``removed`` count sources.
    """

    outcome: RoundOutcome
    said: str = ""
    slides: tuple[int, ...] = ()
    stayed: tuple[int, ...] = ()
    unknown: tuple[int, ...] = ()
    added: int = 0
    removed: int = 0
    notes: int = 0

    def as_payload(self) -> dict[str, object]:
        """The answer as JSON."""
        return {
            _OUTCOME: self.outcome.value,
            _SAID: whole_words(self.said),
            "slides": list(self.slides),
            "stayed": list(self.stayed),
            "unknown": list(self.unknown),
            "added": self.added,
            "removed": self.removed,
            _NOTES: self.notes,
        }


def round_answers(state: Mapping[str, object]) -> dict[str, object]:
    """The stored answer of each step that has one."""
    raw = state.get(STATE_FIELD_ROUND_ANSWERS)
    return dict(raw) if isinstance(raw, dict) else {}


def answer_at(state: Mapping[str, object], phase: str) -> Mapping[str, object]:
    """The stored answer of ``phase``; empty when there is none."""
    answer = round_answers(state).get(phase)
    return answer if isinstance(answer, dict) else {}


def outcome_at(state: Mapping[str, object], phase: str) -> RoundOutcome | None:
    """What came of the newest round of ``phase``."""
    raw = answer_at(state, phase).get(_OUTCOME)
    return next((each for each in RoundOutcome if each == raw), None)


def notes_answered(state: Mapping[str, object], phase: str) -> int:
    """How many notes of ``phase`` were already answered."""
    count = answer_at(state, phase).get(_NOTES)
    return count if isinstance(count, int) else 0


def with_answer(
    state: Mapping[str, object], phase: str, answer: RoundAnswer | None
) -> dict[str, object]:
    """The state update that stores ``answer``; None forgets the stored one."""
    answers = round_answers(state)
    answers.pop(phase, None)
    if answer is not None:
        answers[phase] = answer.as_payload()
    return {STATE_FIELD_ROUND_ANSWERS: answers}


__all__ = [
    "STATE_FIELD_ROUND_ANSWERS",
    "RoundAnswer",
    "RoundOutcome",
    "answer_at",
    "notes_answered",
    "outcome_at",
    "round_answers",
    "with_answer",
]
