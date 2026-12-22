"""A chat model that records every prompt it is asked and replies from a script."""

from __future__ import annotations

import difflib
import itertools
import json
from dataclasses import dataclass, field

from langchain_core.messages import AIMessage, BaseMessage

PROMPT_SEPARATOR = "\n\n<<<<<< next call >>>>>>\n\n"
_MESSAGE_SEPARATOR = "\n\n<<< next message >>>\n\n"


def _prompt_text(prompt: str | list[BaseMessage]) -> str:
    if isinstance(prompt, str):
        return prompt
    return _MESSAGE_SEPARATOR.join(str(message.content) for message in prompt)


@dataclass
class RecordingModel:
    """Replies ``answers`` in order and keeps each prompt with its sampling options."""

    answers: list[str]
    calls: list[str] = field(default_factory=list)

    async def ainvoke(
        self, prompt: str | list[BaseMessage], config: object = None, **options: object
    ) -> AIMessage:
        """Record the call; an unscripted extra call fails the test."""
        if len(self.calls) >= len(self.answers):
            msg = f"unscripted model call #{len(self.calls) + 1}"
            raise AssertionError(msg)
        answer = self.answers[len(self.calls)]
        header = f"options: {json.dumps(options, sort_keys=True)}\n\n"
        self.calls.append(header + _prompt_text(prompt))
        return AIMessage(content=answer)

    def bind(self, **options: object) -> _BoundModel:
        """The same recorder with ``options`` added to every call."""
        return _BoundModel(self, options)

    def text(self) -> str:
        """The first prompt in full, then what each later one changes in the previous.

        Slide prompts share most of their text; storing only the changes keeps the
        files reviewable and still moves on any changed word.
        """
        assert len(self.calls) == len(self.answers), "a scripted model call is missing"
        changes = [
            "\n".join(
                difflib.unified_diff(
                    before.splitlines(), after.splitlines(), lineterm="", n=0
                )
            )
            for before, after in itertools.pairwise(self.calls)
        ]
        return PROMPT_SEPARATOR.join([self.calls[0], *changes])


@dataclass(frozen=True)
class _BoundModel:
    model: RecordingModel
    options: dict[str, object]

    async def ainvoke(
        self, prompt: str | list[BaseMessage], config: object = None, **options: object
    ) -> AIMessage:
        return await self.model.ainvoke(prompt, config, **{**self.options, **options})


__all__ = ["PROMPT_SEPARATOR", "RecordingModel"]
