"""Errors of the business profile module."""

from __future__ import annotations

from rag_backend.modules.business_profile.constants import (
    ERR_AVATAR_MISSING,
    ERR_COMPANY_CHOICE_REFUSED,
    ERR_COMPANY_DAILY_LIMIT,
    ERR_COMPANY_NOT_SERVED,
    ERR_FOREIGN_PROFILE,
    ERR_MODE_NOT_OFFERED,
    ERR_NOT_IN_COMPANY,
    ERR_PUBLICATION_REFUSED,
    ERR_UNUSABLE_SNAPSHOT,
)


class BusinessProfileError(ValueError):
    """A profile cannot be used; names the file and the field, never the value."""

    def __init__(self, source: str, field: str, reason: str) -> None:
        super().__init__(f"{source}: {field}: {reason}")
        self.source = source
        self.field = field
        self.reason = reason


class CarouselProfileError(Exception):
    """This deployment refuses the carousel; ``code`` is stable for clients.

    Not a ``ValueError``, so no caller mistakes it for bad generated content.
    """

    code: str = ""

    def __init__(self) -> None:
        super().__init__(self.code)


class ForeignProfileError(CarouselProfileError):
    """The carousel belongs to a profile another deployment serves."""

    code = ERR_FOREIGN_PROFILE


class MissingAvatarError(CarouselProfileError):
    """The last slide needs an avatar and neither project nor profile has one."""

    code = ERR_AVATAR_MISSING


class UnusableSnapshotError(CarouselProfileError):
    """The profile stored on the carousel is missing, changed or unreadable."""

    code = ERR_UNUSABLE_SNAPSHOT

    def __init__(self, reason: str) -> None:
        super().__init__()
        self.reason = reason


class ModeNotOfferedError(CarouselProfileError):
    """The deployment's profile does not publish this content mode."""

    code = ERR_MODE_NOT_OFFERED


class CompanyChoiceError(CarouselProfileError):
    """The request may not work as the company it asks for."""

    code = ERR_COMPANY_CHOICE_REFUSED


class CompanyNotServedError(CompanyChoiceError):
    """The request asks for a company this deployment does not serve."""

    code = ERR_COMPANY_NOT_SERVED


class NotInCompanyError(CompanyChoiceError):
    """The owner's material or screen, asked for in a company."""

    code = ERR_NOT_IN_COMPANY


class CompanyDailyLimitError(CarouselProfileError):
    """The company's users created all the carousels they may in one day."""

    code = ERR_COMPANY_DAILY_LIMIT


class PublicationRefusedError(CarouselProfileError):
    """The deployment's or the carousel's profile does not allow publication.

    ``code`` says why when the carousel's own profile cannot be used.
    """

    def __init__(self, code: str = ERR_PUBLICATION_REFUSED) -> None:
        self.code = code
        super().__init__()


__all__ = [
    "BusinessProfileError",
    "CarouselProfileError",
    "CompanyChoiceError",
    "CompanyDailyLimitError",
    "CompanyNotServedError",
    "ForeignProfileError",
    "MissingAvatarError",
    "ModeNotOfferedError",
    "NotInCompanyError",
    "PublicationRefusedError",
    "UnusableSnapshotError",
]
