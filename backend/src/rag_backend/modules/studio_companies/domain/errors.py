"""Refusals of the studio companies module; ``code`` is stable for clients."""

from __future__ import annotations

from rag_backend.domain.constants.carousel_rubric import ERR_RUBRIC_NOT_FOUND
from rag_backend.modules.studio_companies.constants import (
    ERR_COMPANY_ENTERED,
    ERR_COMPANY_UNKNOWN,
    ERR_DOCUMENT_KIND,
    ERR_DOCUMENT_NO_TEXT,
    ERR_DOCUMENT_TOO_LARGE,
    ERR_DOCUMENT_TOO_LONG,
    ERR_DOCUMENT_UNKNOWN,
    ERR_DOCUMENT_UNREADABLE,
    ERR_DOCUMENTS,
    ERR_INSURANCE_ASK_AGAIN,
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


class InsuranceAskAgainError(StudioCompanyError):
    """The company says it sells no insurance, and its own words say it does."""

    code = ERR_INSURANCE_ASK_AGAIN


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


class DocumentLimitError(StudioCompanyError):
    """The company has all the documents it may have."""

    code = ERR_DOCUMENTS


class DocumentUnknownError(StudioCompanyError):
    """The company has no such document."""

    code = ERR_DOCUMENT_UNKNOWN


class DocumentRefusedError(StudioCompanyError):
    """The file cannot become a document; each kind of reason has its own code."""


class DocumentTooLargeError(DocumentRefusedError):
    """The file has more bytes than fit."""

    code = ERR_DOCUMENT_TOO_LARGE


class DocumentKindError(DocumentRefusedError):
    """The content is of no accepted kind, or not what the name says."""

    code = ERR_DOCUMENT_KIND


class DocumentTooLongError(DocumentRefusedError):
    """It has more pages or more text than fit."""

    code = ERR_DOCUMENT_TOO_LONG


class DocumentUnreadableError(DocumentRefusedError):
    """It is broken, locked, or takes too long to read."""

    code = ERR_DOCUMENT_UNREADABLE


class DocumentWithoutTextError(DocumentRefusedError):
    """It was read and has no words, like a scanned page."""

    code = ERR_DOCUMENT_NO_TEXT


__all__ = [
    "AutopilotNotAllowedError",
    "CompanyEnteredError",
    "CompanyUnknownError",
    "DocumentKindError",
    "DocumentLimitError",
    "DocumentRefusedError",
    "DocumentTooLargeError",
    "DocumentTooLongError",
    "DocumentUnknownError",
    "DocumentUnreadableError",
    "DocumentWithoutTextError",
    "InsuranceAskAgainError",
    "InvitationNotValidError",
    "LimitReachedError",
    "NoAnswersError",
    "NotACompanyError",
    "PeopleLimitError",
    "RubricLimitError",
    "RubricUnknownError",
    "StudioCompanyError",
]
