"""Bot API replies for a webhook: answer, edit, ForceReply, and plain text."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass

import httpx
import structlog

from rag_backend.modules.autopilot.domain.owner_ports import (
    CallbackAnswer,
    ForceReplyPrompt,
    MessageEdit,
    OwnerAlbum,
    OwnerText,
)
from rag_backend.modules.autopilot.infrastructure.telegram_payload import (
    cover_album,
    empty_markup,
    force_reply_markup,
    inline_markup,
)
from rag_backend.modules.autopilot.notify_constants import (
    FIELD_CAPTION,
    FIELD_CHAT_ID,
    FIELD_MEDIA,
    FIELD_MESSAGE_ID,
    FIELD_REPLY_MARKUP,
    FIELD_TEXT,
    MEDIA_TYPE_PHOTO,
    TELEGRAM_ALBUM_MIN,
    TELEGRAM_API_HOST,
    TELEGRAM_HTTP_TIMEOUT_SECONDS,
    TELEGRAM_METHOD_MEDIA_GROUP,
    TELEGRAM_METHOD_MESSAGE,
    TELEGRAM_METHOD_PHOTO,
)
from rag_backend.modules.autopilot.webhook_constants import (
    FIELD_CALLBACK_QUERY_ID,
    LOG_WEBHOOK_REPLY_FAILED,
    TELEGRAM_METHOD_ANSWER,
    TELEGRAM_METHOD_EDIT_TEXT,
)

logger = structlog.get_logger()


@dataclass(frozen=True, kw_only=True)
class ReplyClientConfig:
    """Bot token and an optional client. The token is never logged."""

    token: str
    client: httpx.AsyncClient | None = None


@dataclass(frozen=True, kw_only=True)
class _Json:
    """A JSON request body."""

    data: dict[str, object]


@dataclass(frozen=True, kw_only=True)
class _Form:
    """A multipart request body."""

    data: dict[str, str]
    files: dict[str, tuple[str, bytes, str]]


class TelegramOwnerMessenger:
    """Best-effort replies. A transport error does not undo the run transition."""

    def __init__(self, config: ReplyClientConfig) -> None:
        self._token = config.token.strip()
        self._client = config.client
        self._owned = config.client is None

    async def answer(self, command: CallbackAnswer) -> None:
        """Stop the button spinner."""
        await self._send_json(
            TELEGRAM_METHOD_ANSWER,
            {
                FIELD_CALLBACK_QUERY_ID: command.callback_id,
                FIELD_TEXT: command.text,
            },
        )

    async def edit(self, command: MessageEdit) -> None:
        """Replace the keyboard message. An empty keyboard removes the buttons."""
        markup: dict[str, object]
        if command.keyboard is None:
            markup = empty_markup()
        else:
            markup = inline_markup(command.keyboard)
        await self._send_json(
            TELEGRAM_METHOD_EDIT_TEXT,
            {
                FIELD_CHAT_ID: command.chat_id,
                FIELD_MESSAGE_ID: command.message_id,
                FIELD_TEXT: command.text,
                FIELD_REPLY_MARKUP: markup,
            },
        )

    async def ask(self, command: ForceReplyPrompt) -> None:
        """Send the rework prompt with ForceReply."""
        await self._send_json(
            TELEGRAM_METHOD_MESSAGE,
            {
                FIELD_CHAT_ID: command.chat_id,
                FIELD_TEXT: command.text,
                FIELD_REPLY_MARKUP: force_reply_markup(),
            },
        )

    async def tell(self, command: OwnerText) -> None:
        """Send one text message, with inline buttons when it has a keyboard."""
        data: dict[str, object] = {
            FIELD_CHAT_ID: command.chat_id,
            FIELD_TEXT: command.text,
        }
        if command.keyboard is not None:
            data[FIELD_REPLY_MARKUP] = inline_markup(command.keyboard)
        await self._send_json(TELEGRAM_METHOD_MESSAGE, data)

    async def show(self, command: OwnerAlbum) -> None:
        """Send the pictures, then ``then``; only ``otherwise`` when they failed."""
        sent = await self._pictures(command)
        await self.tell(command.then if sent else command.otherwise)

    async def _pictures(self, command: OwnerAlbum) -> bool:
        """One album, or a photo when there is only one; whether Telegram took it.

        An unreadable picture is logged and nothing is sent.
        """
        try:
            files, media = await asyncio.to_thread(
                cover_album, command.paths, command.caption
            )
        except (OSError, ValueError) as exc:
            _log_failure(TELEGRAM_METHOD_MEDIA_GROUP, exc)
            return False
        data = {FIELD_CHAT_ID: command.chat_id}
        if len(media) >= TELEGRAM_ALBUM_MIN:
            data[FIELD_MEDIA] = json.dumps(media)
            album = _Form(data=data, files=files)
            return await self._post(TELEGRAM_METHOD_MEDIA_GROUP, album)
        (item,), (picture,) = media, files.values()
        photo = _Form(
            data={**data, FIELD_CAPTION: item[FIELD_CAPTION]},
            files={MEDIA_TYPE_PHOTO: picture},
        )
        return await self._post(TELEGRAM_METHOD_PHOTO, photo)

    async def _send_json(self, method: str, data: dict[str, object]) -> None:
        await self._post(method, _Json(data=data))

    async def _post(self, method: str, body: _Json | _Form) -> bool:
        """True when Telegram accepted the request; a failure is logged."""
        if not self._token:
            logger.info(LOG_WEBHOOK_REPLY_FAILED, method=method, reason="no_token")
            return False
        client = self._client or httpx.AsyncClient(
            timeout=TELEGRAM_HTTP_TIMEOUT_SECONDS,
        )
        try:
            if isinstance(body, _Form):
                response = await client.post(
                    _url(self._token, method), data=body.data, files=body.files
                )
            else:
                response = await client.post(_url(self._token, method), json=body.data)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            _log_failure(method, exc)
            return False
        finally:
            if self._owned and self._client is None:
                await client.aclose()
        return True


def _log_failure(method: str, exc: Exception) -> None:
    logger.info(
        LOG_WEBHOOK_REPLY_FAILED, method=method, error_type=exc.__class__.__name__
    )


def _url(token: str, method: str) -> str:
    return f"{TELEGRAM_API_HOST}/bot{token}/{method}"
