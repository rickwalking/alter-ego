"""A writer whose model answers from a script."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping

import pytest
from langchain_core.language_models import BaseChatModel

from rag_backend.api.dependencies import slide_reword
from rag_backend.api.middleware.rate_limiting import limiter
from tests.unit.llm_fakes_ae0391 import CallLog, FakeChat


def as_answer(words: str, other: str = "") -> str:
    """The answer the prompt asks for; ``other`` is the text in the other language."""
    return json.dumps({"words": words, "other": other}, ensure_ascii=False)


class ScriptedWriter:
    """Gives its answers in turn, the last one again and again."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.prompts: list[str] = []
        self.log = CallLog()

    def reply(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]

    @property
    def model(self) -> FakeChat:
        return FakeChat(reply=self.reply, log=self.log)


Script = Callable[..., ScriptedWriter]


def use_model(monkeypatch: pytest.MonkeyPatch, model: BaseChatModel) -> None:
    """Ask ``model`` instead of the fast role."""
    monkeypatch.setattr(slide_reword, "get_reword_model", lambda: model)


@pytest.fixture
def script(monkeypatch: pytest.MonkeyPatch) -> Script:
    """Make the model answer with these words."""
    limiter.reset()

    def _script(*words: str) -> ScriptedWriter:
        writer = ScriptedWriter(*(as_answer(each) for each in words))
        use_model(monkeypatch, writer.model)
        return writer

    return _script


def selecting(text: str, words: str) -> Mapping[str, object]:
    """The selection of ``words`` in ``text``, as the page sends it."""
    start = text.index(words)
    return {"start": start, "end": start + len(words), "words": words}


__all__ = ["Script", "ScriptedWriter", "as_answer", "script", "selecting", "use_model"]
