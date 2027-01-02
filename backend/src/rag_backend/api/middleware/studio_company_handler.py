"""HTTP answers for what a company may not do or has no more of."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from rag_backend.api.middleware.coded_error_handler import CODE_FIELD, DETAIL_FIELD
from rag_backend.modules.studio_companies import (
    CompanyUnknownError,
    DocumentKindError,
    DocumentRefusedError,
    DocumentTooLargeError,
    DocumentUnknownError,
    InsuranceAskAgainError,
    InvitationNotValidError,
    LimitReachedError,
    RubricUnknownError,
    StudioCompanyError,
)

LIMIT_FIELD = "limit"
_STATUSES: tuple[tuple[type[StudioCompanyError], int], ...] = (
    (LimitReachedError, status.HTTP_429_TOO_MANY_REQUESTS),
    (InvitationNotValidError, status.HTTP_404_NOT_FOUND),
    (CompanyUnknownError, status.HTTP_404_NOT_FOUND),
    (RubricUnknownError, status.HTTP_404_NOT_FOUND),
    (DocumentUnknownError, status.HTTP_404_NOT_FOUND),
    (DocumentTooLargeError, status.HTTP_413_CONTENT_TOO_LARGE),
    (DocumentKindError, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE),
    (InsuranceAskAgainError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (DocumentRefusedError, status.HTTP_422_UNPROCESSABLE_CONTENT),
)


def studio_company_handler(_request: Request, exc: Exception) -> JSONResponse:
    """``{detail, code}``, and the limit that was reached; 409 unless named above."""
    if not isinstance(exc, StudioCompanyError):
        raise exc
    found = (code for kind, code in _STATUSES if isinstance(exc, kind))
    content: dict[str, str | int] = {DETAIL_FIELD: exc.code, CODE_FIELD: exc.code}
    if isinstance(exc, LimitReachedError):
        content[LIMIT_FIELD] = exc.limit
    return JSONResponse(
        status_code=next(found, status.HTTP_409_CONFLICT), content=content
    )


def add_studio_company_handler(app: FastAPI) -> None:
    """Register the handler of the companies' refusals."""
    app.add_exception_handler(StudioCompanyError, studio_company_handler)


__all__ = ["add_studio_company_handler", "studio_company_handler"]
