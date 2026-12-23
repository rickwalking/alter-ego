"""HTTP answers for a carousel this deployment's business profile refuses."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from rag_backend.api.middleware.coded_error_handler import CODE_FIELD, DETAIL_FIELD
from rag_backend.modules.business_profile import (
    CarouselProfileError,
    ModeNotOfferedError,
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


async def carousel_profile_handler(request: Request, exc: Exception) -> JSONResponse:
    """422 for a mode the profile does not offer, 409 for a foreign carousel.

    A refused publication is also stored in the audit log.
    """
    if not isinstance(exc, CarouselProfileError):
        raise exc
    if isinstance(exc, PublicationRefusedError):
        subject = _subject(request)
        await audit_refused_request(
            PublicationRefusal(subject_id=subject, code=exc.code)
        )
    refused_input = isinstance(exc, ModeNotOfferedError)
    return JSONResponse(
        status_code=(
            status.HTTP_422_UNPROCESSABLE_CONTENT
            if refused_input
            else status.HTTP_409_CONFLICT
        ),
        content={DETAIL_FIELD: exc.code, CODE_FIELD: exc.code},
    )


def add_carousel_profile_handler(app: FastAPI) -> None:
    """Register the business profile refusal handler."""
    app.add_exception_handler(CarouselProfileError, carousel_profile_handler)


__all__ = ["add_carousel_profile_handler", "carousel_profile_handler"]
