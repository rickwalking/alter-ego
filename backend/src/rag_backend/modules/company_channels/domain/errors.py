"""Refusals of the company channels module; ``code`` is stable for clients."""

from __future__ import annotations

from rag_backend.modules.company_channels.constants import (
    ERR_CHANNELS_OFF,
    ERR_NOT_A_COMPANY,
    ERR_NOT_CONNECTED,
    ERR_NOT_FOUND,
    ERR_SILENT,
)


class ChannelError(Exception):
    """A request about a company's channel that cannot be done. Never holds a token."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class AccountRefusedError(ChannelError):
    """The token cannot be used; the code says why."""


class ChannelSilentError(ChannelError):
    """The channel did not answer, so nothing is known about the token."""

    def __init__(self) -> None:
        super().__init__(ERR_SILENT)


class ChannelsOffError(ChannelError):
    """This installation cannot store a token encrypted, so it stores none."""

    def __init__(self) -> None:
        super().__init__(ERR_CHANNELS_OFF)


class NotACompanyStudioError(ChannelError):
    """The owner's own studio, whose channels are not set up here."""

    def __init__(self) -> None:
        super().__init__(ERR_NOT_A_COMPANY)


class NotConnectedError(ChannelError):
    """The company has no account on the channel. Nobody else's is used instead."""

    def __init__(self) -> None:
        super().__init__(ERR_NOT_CONNECTED)


class CarouselUnknownError(ChannelError):
    """The company at work has no such carousel."""

    def __init__(self) -> None:
        super().__init__(ERR_NOT_FOUND)


class NotPublishableError(ChannelError):
    """The carousel cannot go out now; the code says why."""


class FactsMissingError(NotPublishableError):
    """``missing`` names the facts an insurance company still has to state."""

    def __init__(self, code: str, missing: tuple[str, ...]) -> None:
        self.missing = missing
        super().__init__(code)


class TimeRefusedError(ChannelError):
    """The time is past or too far ahead."""


class ProofRefusedError(ChannelError):
    """The file cannot be the proof of an approval; the code says why."""


class ProofTooLargeError(ProofRefusedError):
    """It is larger than one may be."""


class ProofKindError(ProofRefusedError):
    """Its content is damaged or of a kind that is not taken."""


class ProofUnknownError(ChannelError):
    """The company at work has no such file on this carousel."""

    def __init__(self) -> None:
        super().__init__(ERR_NOT_FOUND)


__all__ = [
    "AccountRefusedError",
    "CarouselUnknownError",
    "ChannelError",
    "ChannelSilentError",
    "ChannelsOffError",
    "FactsMissingError",
    "NotACompanyStudioError",
    "NotConnectedError",
    "NotPublishableError",
    "ProofKindError",
    "ProofRefusedError",
    "ProofTooLargeError",
    "ProofUnknownError",
    "TimeRefusedError",
]
