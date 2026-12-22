"""Which prompt file the current model call was sent, for the tracing layer."""

from __future__ import annotations

from collections.abc import Generator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from types import MappingProxyType

_prompt_trace: ContextVar[Mapping[str, str]] = ContextVar(
    "prompt_trace", default=MappingProxyType({})
)


@contextmanager
def prompt_trace(trace: Mapping[str, str]) -> Generator[None, None, None]:
    """Record which prompt file the enclosed LLM calls (and retries) were sent."""
    token = _prompt_trace.set(trace)
    try:
        yield
    finally:
        _prompt_trace.reset(token)


def current_prompt_trace() -> Mapping[str, str]:
    """The trace of the enclosing ``prompt_trace``; empty outside one."""
    return _prompt_trace.get()


__all__ = ["current_prompt_trace", "prompt_trace"]
