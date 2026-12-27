"""What LinkedIn answers, and what a refusal means."""

from __future__ import annotations

from http import HTTPStatus
from typing import TypeVar

import httpx
import structlog
from pydantic import BaseModel, Field, SecretStr, ValidationError

from rag_backend.modules.linkedin.constants import LOG_REFUSED, Problem
from rag_backend.modules.linkedin.domain.models import LinkedInProblemError

logger = structlog.get_logger(__name__)

AnswerT = TypeVar("AnswerT", bound=BaseModel)

_PROBLEMS: dict[int, Problem] = {
    HTTPStatus.UNAUTHORIZED: Problem.CONNECTION_ENDED,
    HTTPStatus.FORBIDDEN: Problem.PERMISSION_MISSING,
    HTTPStatus.TOO_MANY_REQUESTS: Problem.TOO_MANY,
}


class TokenAnswer(BaseModel):
    """The answer to a code."""

    access_token: SecretStr
    expires_in: int = Field(gt=0)
    scope: str = ""


class MemberAnswer(BaseModel):
    """Whose profile it is."""

    sub: str = Field(min_length=1)
    name: str = ""


class UploadPlace(BaseModel):
    """Where the file goes, and its address afterwards."""

    address: str = Field(alias="uploadUrl")
    document: str


class UploadAnswer(BaseModel):
    """The answer to the start of an upload."""

    value: UploadPlace


class DocumentAnswer(BaseModel):
    """How far LinkedIn is with a document."""

    status: str = ""


class RefusalAnswer(BaseModel):
    """The part of a refusal that is safe to log."""

    code: str = ""


def checked(response: httpx.Response) -> httpx.Response:
    """The response, or the problem a refusal stands for."""
    if response.is_success:
        return response
    logger.warning(LOG_REFUSED, status=response.status_code, code=_code(response))
    if response.is_server_error:
        raise LinkedInProblemError(Problem.UNREACHABLE)
    raise LinkedInProblemError(_PROBLEMS.get(response.status_code, Problem.REFUSED))


def answer(response: httpx.Response, model: type[AnswerT]) -> AnswerT:
    """The checked answer; an answer nobody can read counts as none."""
    try:
        return model.model_validate_json(checked(response).content)
    except ValidationError:
        raise LinkedInProblemError(Problem.UNREACHABLE) from None


def _code(response: httpx.Response) -> str:
    try:
        return RefusalAnswer.model_validate_json(response.content).code
    except ValidationError:
        return ""


__all__ = [
    "DocumentAnswer",
    "MemberAnswer",
    "TokenAnswer",
    "UploadAnswer",
    "answer",
    "checked",
]
