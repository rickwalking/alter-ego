"""What a person answers to set up their studio.

These answers are all that is stored of a company created here. Its profile is made from
them each time, so whatever the studio learns to do reaches every company at once.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

_NAME = StringConstraints(strip_whitespace=True, min_length=2, max_length=60)
_LINE = StringConstraints(strip_whitespace=True, min_length=3, max_length=300)
_HANDLE = StringConstraints(
    strip_whitespace=True, to_lower=True, pattern=r"^@?[a-zA-Z0-9._]{1,30}$"
)
_FACT = StringConstraints(strip_whitespace=True, min_length=3, max_length=120)
_REGISTRATION = StringConstraints(
    strip_whitespace=True, max_length=40, pattern=r"\d{3}"
)
_COLOR = StringConstraints(to_lower=True, pattern=r"^#[0-9a-fA-F]{6}$")


class Speaker(StrEnum):
    """Who the carousels sound like."""

    COMPANY = "company"
    PERSON = "person"


class _Answer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class StudioColors(_Answer):
    """The two colors a person chooses; the others of the slides follow from them."""

    main: Annotated[str, _COLOR]
    accent: Annotated[str, _COLOR]


class InsuranceAnswers(_Answer):
    """Whether the company sells or advertises insurance, and the facts that needs.

    ``asked_again`` says that a no was repeated after the plain second question. A fact
    may be left open; until all are there, the company does not publish.
    """

    sells: bool
    asked_again: bool = False
    registration: Annotated[str, _REGISTRATION] | None = None
    insurer: Annotated[str, _FACT] | None = None
    approver_name: Annotated[str, _FACT] | None = None
    approver_role: Annotated[str, _FACT] | None = None


class StudioAnswers(_Answer):
    """The studio in the words of whoever set it up.

    ``insurance`` is None in a studio from before the question.
    """

    name: Annotated[str, _NAME]
    handle: Annotated[str, _HANDLE] | None = None
    about: Annotated[str, _LINE]
    audience: Annotated[str, _LINE]
    speaker: Speaker
    colors: StudioColors
    insurance: InsuranceAnswers | None = None


__all__ = ["InsuranceAnswers", "Speaker", "StudioAnswers", "StudioColors"]
