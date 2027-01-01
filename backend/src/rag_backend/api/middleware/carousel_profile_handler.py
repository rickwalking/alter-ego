"""HTTP answers for a carousel this deployment's business profile refuses."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from rag_backend.api.middleware.coded_error_handler import CODE_FIELD, DETAIL_FIELD
from rag_backend.modules.business_profile import (
    CarouselProfileError,
    CompanyChoiceError,
    ModeNotOfferedError,
    PictureChoiceError,
    PublicationRefusal,
    PublicationRefusedError,
    audit_refused_request,
)

_SUBJECT_PARAMS = ("project_id", "post_id")
_NO_SUBJECT = "deployment"


def _subject(request: Request) -> str:
    """The carousel or blog post of the route, when it has one."""
    params = request.path_params
    found = (str(params[name]) for name in _SUBJECT_PARAMS if name in params)
    return next(found, _NO_SUBJECT)


def _status(refusal: CarouselProfileError) -> int:
    if isinstance(refusal, ModeNotOfferedError | PictureChoiceError):
        return status.HTTP_422_UNPROCESSABLE_CONTENT
    if isinstance(refusal, CompanyChoiceError):
        return status.HTTP_403_FORBIDDEN
    return status.HTTP_409_CONFLICT


async def carousel_profile_handler(request: Request, exc: Exception) -> JSONResponse:
    """422 for what the studio does not offer, 403 for a refused company choice.

    Any other refusal is a 409: the carousel is not this deployment's.

    A refused publication is also stored in the audit log.
    """
    if not isinstance(exc, CarouselProfileError):
        raise exc
    if isinstance(exc, PublicationRefusedError):
        subject = _subject(request)
        await audit_refused_request(
            PublicationRefusal(subject_id=subject, code=exc.code)
        )
    return JSONResponse(
        status_code=_status(exc),
        content={DETAIL_FIELD: exc.code, CODE_FIELD: exc.code},
    )


def add_carousel_profile_handler(app: FastAPI) -> None:
    """Register the business profile refusal handler."""
    app.add_exception_handler(CarouselProfileError, carousel_profile_handler)


__all__ = ["add_carousel_profile_handler", "carousel_profile_handler"]
