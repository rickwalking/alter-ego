"""HTTP answers for a channel that cannot be connected or used."""

from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from rag_backend.api.middleware.coded_error_handler import CODE_FIELD, DETAIL_FIELD
from rag_backend.modules.company_channels.domain.errors import (
    AccountRefusedError,
    CarouselUnknownError,
    ChannelError,
    ChannelSilentError,
    ChannelsOffError,
    ProofKindError,
    ProofRefusedError,
    ProofTooLargeError,
    ProofUnknownError,
    TimeRefusedError,
)

_STATUSES: tuple[tuple[type[ChannelError], int], ...] = (
    (CarouselUnknownError, status.HTTP_404_NOT_FOUND),
    (ProofUnknownError, status.HTTP_404_NOT_FOUND),
    (ProofTooLargeError, status.HTTP_413_CONTENT_TOO_LARGE),
    (ProofKindError, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE),
    (ProofRefusedError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (AccountRefusedError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (TimeRefusedError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (ChannelSilentError, status.HTTP_503_SERVICE_UNAVAILABLE),
    (ChannelsOffError, status.HTTP_503_SERVICE_UNAVAILABLE),
)


def channel_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    """``{detail, code}``; 409 unless named above."""
    if not isinstance(exc, ChannelError):
        raise exc
    found = (code for kind, code in _STATUSES if isinstance(exc, kind))
    return JSONResponse(
        status_code=next(found, status.HTTP_409_CONFLICT),
        content={DETAIL_FIELD: exc.code, CODE_FIELD: exc.code},
    )


def add_company_channels(app: FastAPI) -> None:
    """Add the endpoints of the companies' channels and their refusals."""
    from rag_backend.modules.company_channels.api.connection_router import (
        router as connection_router,
    )
    from rag_backend.modules.company_channels.api.publication_router import (
        router as publication_router,
    )

    app.include_router(connection_router, prefix="/api")
    app.include_router(publication_router, prefix="/api")
    app.add_exception_handler(ChannelError, channel_error_handler)


__all__ = ["add_company_channels", "channel_error_handler"]
