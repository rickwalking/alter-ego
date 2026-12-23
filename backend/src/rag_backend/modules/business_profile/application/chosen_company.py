"""The company chosen for the current request.

A request handler reads it; a worker has none. It is bound only after the server
checked the choice, and holds for the request that brought it.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_chosen: ContextVar[str | None] = ContextVar("chosen_company", default=None)


def chosen_company_key() -> str | None:
    """The chosen company's key; None is the deployment's own profile."""
    return _chosen.get()


@contextmanager
def company_chosen(key: str | None) -> Iterator[None]:
    """Work as ``key`` inside the block."""
    before = _chosen.get()
    _chosen.set(key)
    try:
        yield
    finally:
        _chosen.set(before)


__all__ = ["chosen_company_key", "company_chosen"]
