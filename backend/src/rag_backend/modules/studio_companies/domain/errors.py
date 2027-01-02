"""Refusals of the studio companies module; ``code`` is stable for clients."""

from __future__ import annotations

from rag_backend.domain.constants.carousel_rubric import ERR_RUBRIC_NOT_FOUND
from rag_backend.modules.studio_companies.constants import (
    ERR_COMPANY_ENTERED,
    ERR_COMPANY_UNKNOWN,
    ERR_INVITATION,
    ERR_NO_ANSWERS,
    ERR_NO_AUTOPILOT,
    ERR_NOT_A_COMPANY,
    ERR_PEOPLE,
    ERR_RUBRICS,
)


class StudioCompanyError(Exception):
    """A request about a company that cannot be done."""

    code: str = ""

    def __init__(self) -> None:
        super().__init__(self.code)


class LimitReachedError(StudioCompanyError):
    """Nothing is left of what was asked for; ``limit`` is how much there was."""

    def __init__(self, code: str, limit: int) -> None:
        self.code = code
        self.limit = limit
        super().__init__()


class PeopleLimitError(StudioCompanyError):
    """The company has all the people it may have."""

    code = ERR_PEOPLE


class AutopilotNotAllowedError(StudioCompanyError):
    """The owner did not allow this company the autopilot."""

    code = ERR_NO_AUTOPILOT


class InvitationNotValidError(StudioCompanyError):
    """The link is wrong, was used, was replaced or is too old: never says which."""

    code = ERR_INVITATION


class CompanyUnknownError(StudioCompanyError):
    """There is no such company."""

    code = ERR_COMPANY_UNKNOWN


class CompanyEnteredError(StudioCompanyError):
    """The invited person set up the studio already."""

    code = ERR_COMPANY_ENTERED


class NoAnswersError(StudioCompanyError):
    """The studio was not set up with answers, so there are none to change."""

    code = ERR_NO_ANSWERS


class NotACompanyError(StudioCompanyError):
    """The request works as the owner's own studio, which has its rubrics elsewhere."""

    code = ERR_NOT_A_COMPANY


class RubricUnknownError(StudioCompanyError):
    """The company made no such rubric, or does not offer it any more."""

    code = ERR_RUBRIC_NOT_FOUND


class RubricLimitError(StudioCompanyError):
    """The company has all the rubrics it may have."""

    code = ERR_RUBRICS


__all__ = [
    "AutopilotNotAllowedError",
    "CompanyEnteredError",
    "CompanyUnknownError",
    "InvitationNotValidError",
    "LimitReachedError",
    "NoAnswersError",
    "NotACompanyError",
    "PeopleLimitError",
    "RubricLimitError",
    "RubricUnknownError",
    "StudioCompanyError",
]
