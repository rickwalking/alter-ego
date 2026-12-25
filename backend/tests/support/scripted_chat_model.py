"""A chat model that answers from a script, for the real agent graph."""

from __future__ import annotations

from collections.abc import Iterator

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    convert_to_openai_messages,
)
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import Field


class ScriptedChatModel(BaseChatModel):
    """Replays its replies and keeps the messages as a provider gets them."""

    replies: list[AIMessage]
    seen: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, *_args: object, **_kwargs: object) -> ScriptedChatModel:
        return self

    def _generate(
        self, messages: list[BaseMessage], *_args: object, **_kwargs: object
    ) -> ChatResult:
        self.seen.append(str(convert_to_openai_messages(messages)))
        return ChatResult(generations=[ChatGeneration(message=self.replies.pop(0))])

    def _stream(
        self, messages: list[BaseMessage], *_args: object, **_kwargs: object
    ) -> Iterator[ChatGenerationChunk]:
        reply = self._generate(messages).generations[0].message
        assert isinstance(reply, AIMessage)
        yield ChatGenerationChunk(
            message=AIMessageChunk(content=reply.content, tool_calls=reply.tool_calls)
        )
