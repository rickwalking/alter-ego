"""Errors of the business profile module."""

from __future__ import annotations

from rag_backend.modules.business_profile.constants import (
    ERR_AVATAR_MISSING,
    ERR_COMPANY_CHOICE_REFUSED,
    ERR_COMPANY_NOT_SERVED,
    ERR_COMPANY_PAUSED,
    ERR_COVER_GONE,
    ERR_COVER_NOT_A_CHOICE,
    ERR_DESIGN_TAKES_NO_PICTURES,
    ERR_FACTS_MISSING,
    ERR_FOREIGN_PROFILE,
    ERR_MODE_NOT_OFFERED,
    ERR_NOT_IN_COMPANY,
    ERR_PICTURES_NOT_A_CHOICE,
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


class PictureChoiceError(CarouselProfileError):
    """The carousel cannot choose what its slides show."""


class PicturesNotAChoiceError(PictureChoiceError):
    """The studio's template always shows pictures, so there is nothing to choose."""

    code = ERR_PICTURES_NOT_A_CHOICE


class DesignTakesNoPicturesError(PictureChoiceError):
    """The design family draws every slide itself."""

    code = ERR_DESIGN_TAKES_NO_PICTURES


class CoverNotAChoiceError(PictureChoiceError):
    """The studio makes its covers another way, so there is nothing to choose."""

    code = ERR_COVER_NOT_A_CHOICE


class CoverGoneError(PictureChoiceError):
    """The company keeps no such picture for a new carousel, or not any more."""

    code = ERR_COVER_GONE


class CompanyChoiceError(CarouselProfileError):
    """The request may not work as the company it asks for."""

    code = ERR_COMPANY_CHOICE_REFUSED


class CompanyNotServedError(CompanyChoiceError):
    """The request asks for a company this deployment does not serve."""

    code = ERR_COMPANY_NOT_SERVED


class NotInCompanyError(CompanyChoiceError):
    """The owner's material or screen, asked for in a company."""

    code = ERR_NOT_IN_COMPANY


class CompanyPausedError(CompanyChoiceError):
    """The company's own user, while the owner paused the company."""

    code = ERR_COMPANY_PAUSED


class PublicationRefusedError(CarouselProfileError):
    """The deployment's or the carousel's profile does not allow publication.

    ``code`` says why when the carousel's own profile cannot be used.
    """

    def __init__(self, code: str = ERR_PUBLICATION_REFUSED) -> None:
        self.code = code
        super().__init__()


class InsuranceFactsMissingError(PublicationRefusedError):
    """A company with claim rules did not state all it needs; ``missing`` names it."""

    def __init__(self, missing: tuple[str, ...]) -> None:
        self.missing = missing
        super().__init__(ERR_FACTS_MISSING)


__all__ = [
    "BusinessProfileError",
    "CarouselProfileError",
    "CompanyChoiceError",
    "CompanyNotServedError",
    "CompanyPausedError",
    "CoverGoneError",
    "CoverNotAChoiceError",
    "DesignTakesNoPicturesError",
    "ForeignProfileError",
    "InsuranceFactsMissingError",
    "MissingAvatarError",
    "ModeNotOfferedError",
    "NotInCompanyError",
    "PictureChoiceError",
    "PicturesNotAChoiceError",
    "PublicationRefusedError",
    "UnusableSnapshotError",
]
