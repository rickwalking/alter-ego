"""The company chosen for the current request.

A request handler reads it; a worker has none. It is bound only after the server
checked the choice, and holds for the request that brought it.

An administrator chooses a company; a company's own user always works as theirs.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_chosen: ContextVar[str | None] = ContextVar("chosen_company", default=None)
_member: ContextVar[bool] = ContextVar("company_member", default=False)


def chosen_company_key() -> str | None:
    """The chosen company's key; None is the deployment's own profile."""
    return _chosen.get()


def works_as_member() -> bool:
    """Whether the request comes from a company's own user."""
    return _member.get()


@contextmanager
def company_member(key: str) -> Iterator[None]:
    """Work inside the block as a user who only has the company ``key``."""
    before = _member.get()
    _member.set(True)
    try:
        with company_chosen(key):
            yield
    finally:
        _member.set(before)


@contextmanager
def company_chosen(key: str | None) -> Iterator[None]:
    """Work as ``key`` inside the block."""
    before = _chosen.get()
    _chosen.set(key)
    try:
        yield
    finally:
        _chosen.set(before)


__all__ = [
    "chosen_company_key",
    "company_chosen",
    "company_member",
    "works_as_member",
]
