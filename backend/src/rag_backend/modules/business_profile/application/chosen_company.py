"""The company chosen for the current request.

A request handler reads it; a worker has none. It is bound only after the server
checked the choice, and holds for the request that brought it.

An administrator chooses a company; a company's own user always works as theirs.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from rag_backend.modules.business_profile.domain.models import BusinessProfile

_chosen: ContextVar[str | None] = ContextVar("chosen_company", default=None)
_profile: ContextVar[BusinessProfile | None] = ContextVar(
    "chosen_company_profile", default=None
)
_member: ContextVar[bool] = ContextVar("company_member", default=False)


def chosen_company_key() -> str | None:
    """The chosen company's key; None is the deployment's own profile."""
    return _chosen.get()


def chosen_studio_profile() -> BusinessProfile | None:
    """The chosen company's profile, when the company was created in the studio.

    It is read from the database before the request runs. None for any other company,
    whose profile is a file.
    """
    return _profile.get()


def works_as_member() -> bool:
    """Whether the request comes from a company's own user."""
    return _member.get()


@contextmanager
def company_member(key: str, profile: BusinessProfile | None = None) -> Iterator[None]:
    """Work inside the block as a user who only has the company ``key``."""
    before = _member.get()
    _member.set(True)
    try:
        with company_chosen(key, profile):
            yield
    finally:
        _member.set(before)


@contextmanager
def company_chosen(
    key: str | None, profile: BusinessProfile | None = None
) -> Iterator[None]:
    """Work as ``key`` inside the block; ``profile`` when it is not a file."""
    before = _chosen.get(), _profile.get()
    _chosen.set(key)
    _profile.set(profile)
    try:
        yield
    finally:
        _chosen.set(before[0])
        _profile.set(before[1])


__all__ = [
    "chosen_company_key",
    "chosen_studio_profile",
    "company_chosen",
    "company_member",
    "works_as_member",
]
