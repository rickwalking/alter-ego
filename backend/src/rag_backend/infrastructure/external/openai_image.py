"""OpenAI image generation service (gpt-image-2).

Wraps `openai.images.generate` and `openai.images.edit` behind the `EditingImageService`
protocol so the carousel pipeline can swap between Gemini and OpenAI
without touching the agent. The SDK call is sync; we push it to a
thread via `asyncio.to_thread` to keep the agent async-clean.

Error translation happens here so the agent doesn't need to know vendor
error shapes — missing API key and 403 organization-verification errors
are converted into `RuntimeError`s with actionable messages that end up
in the project's `error_message` field and the Gherkin contract.

``_DEFAULT_SIZE`` is wide, for a picture above the text. A picture that fills a tall
slide names its own size.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Final, Literal

from openai import APIError, APIStatusError, OpenAI

from rag_backend.domain.models.picture_edit import PictureEdit
from rag_backend.domain.protocols import EditingImageService

_DEFAULT_MODEL = "gpt-image-2"
_DEFAULT_SIZE = "1536x1024"

_MSG_MISSING_KEY = (
    "OPENAI_API_KEY is not set — add it to the backend .env before "
    "selecting an OpenAI image preset."
)
_MSG_NOT_VERIFIED = (
    "OpenAI returned 403 — the organization likely needs identity "
    "verification at platform.openai.com/settings/organization/general "
    "before gpt-image-2 is available."
)

_EDIT_SIZES: Final[Mapping[str, Literal["1024x1536", "1536x1024"]]] = {
    "1024x1536": "1024x1536",
    "1536x1024": "1536x1024",
}

HTTP_STATUS_FORBIDDEN = 403

_ERR_GENERATION_FAILED = "OpenAI image generation failed: {}"
_ERR_NO_RESPONSE_DATA = "OpenAI image response contained no data"
_ERR_MISSING_B64_JSON = "OpenAI image response missing b64_json payload"
_ERR_NOT_VERIFIED_DETAIL = "{} — {}"
_ERR_DETAIL_FORMAT = ", ".join
_ERROR_FIELD_CODE = "code"
_ERROR_FIELD_MESSAGE = "message"
_ERROR_FIELD_PARAM = "param"
_ERROR_FIELD_TYPE = "type"
_RESPONSE_FIELD_ERROR = "error"
_REQUEST_ID_HEADER = "x-request-id"


class OpenAIImageService(EditingImageService):
    """OpenAI Images 2.0 (`gpt-image-2`) implementation."""

    def __init__(
        self,
        api_key: str,
        model: str = _DEFAULT_MODEL,
        size: str = _DEFAULT_SIZE,
    ) -> None:
        """Store the settings; the client is built lazily.

        A user who never touches an OpenAI preset needs no ``OPENAI_API_KEY``; the
        failure surfaces only when an OpenAI-backed image is actually requested.
        """
        self._api_key = (
            api_key.get_secret_value()
            if hasattr(api_key, "get_secret_value")
            else api_key
        )
        self._model = model
        self._size = size
        self._client: OpenAI | None = None

    def _get_client(self) -> OpenAI:
        if self._client is not None:
            return self._client
        if not self._api_key:
            raise RuntimeError(_MSG_MISSING_KEY)
        self._client = OpenAI(api_key=self._api_key)
        return self._client

    async def generate_image(
        self,
        prompt: str,
        output_path: str,
        size: str | None = None,
    ) -> str:
        return await asyncio.to_thread(
            self._generate_sync, prompt, output_path, size or self._size
        )

    def _generate_sync(self, prompt: str, output_path: str, size: str) -> str:
        """Generate one image synchronously and write it to ``output_path``.

        The SDK types ``size`` as a strict Literal; settings validate it, but mypy
        cannot narrow a runtime string to the literal.
        """
        client = self._get_client()
        with _told_plainly():
            resp = client.images.generate(  # type: ignore[call-overload]
                model=self._model,
                prompt=prompt,
                size=size,
                n=1,
            )
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(_picture_of(resp))
        return output_path

    async def edit_picture(self, edit: PictureEdit) -> bytes:
        """The picture with the asked change, as the model sends it (PNG)."""
        return await asyncio.to_thread(self._edit_sync, edit)

    def _edit_sync(self, edit: PictureEdit) -> bytes:
        client = self._get_client()
        with _told_plainly():
            resp = client.images.edit(
                model=self._model,
                image=edit.source,
                prompt=edit.prompt,
                size=_EDIT_SIZES[edit.size],
                n=1,
            )
        return _picture_of(resp)


@contextmanager
def _told_plainly() -> Iterator[None]:
    """Turn an error of the vendor into a ``RuntimeError`` that says what to do."""
    try:
        yield
    except APIStatusError as exc:
        detail = _openai_status_error_detail(exc)
        detail_str = _ERR_DETAIL_FORMAT(f"{k}={v}" for k, v in detail.items())
        if exc.status_code == HTTP_STATUS_FORBIDDEN:
            raise RuntimeError(
                _ERR_NOT_VERIFIED_DETAIL.format(_MSG_NOT_VERIFIED, detail_str)
            ) from exc
        raise RuntimeError(_ERR_GENERATION_FAILED.format(detail_str)) from exc
    except APIError as exc:
        raise RuntimeError(_ERR_GENERATION_FAILED.format(exc)) from exc


def _picture_of(resp: object) -> bytes:
    data = getattr(resp, "data", None)
    if not data:
        raise RuntimeError(_ERR_NO_RESPONSE_DATA)
    b64 = getattr(data[0], "b64_json", None)
    if not b64:
        raise RuntimeError(_ERR_MISSING_B64_JSON)
    return base64.b64decode(b64)


def _openai_status_error_detail(exc: APIStatusError) -> dict[str, object]:
    """Extract structured error fields from an OpenAI APIStatusError."""
    response = exc.response
    details: dict[str, object] = {"status": exc.status_code}
    request_id = getattr(exc, "request_id", None) or response.headers.get(
        _REQUEST_ID_HEADER
    )
    if request_id:
        details["request_id"] = request_id
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if isinstance(payload, Mapping):
        error_fields = _json_error_fields(payload)
        details.update(error_fields)
    if len(details) == 1:
        details["message"] = str(exc)
    return details


def _json_error_fields(payload: Mapping[object, object]) -> dict[str, str]:
    """Extract type, code, param, and message from the OpenAI error payload."""
    raw_error = payload.get(_RESPONSE_FIELD_ERROR)
    if not isinstance(raw_error, Mapping):
        return {}
    fields: dict[str, str] = {}
    for key in (
        _ERROR_FIELD_TYPE,
        _ERROR_FIELD_CODE,
        _ERROR_FIELD_PARAM,
        _ERROR_FIELD_MESSAGE,
    ):
        value = raw_error.get(key)
        if isinstance(value, str) and value.strip():
            fields[key] = value.strip()
    return fields
