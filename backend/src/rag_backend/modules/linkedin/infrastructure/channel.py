"""LinkedIn's documents and posts over HTTP."""

from __future__ import annotations

import asyncio
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from urllib.parse import quote, urlsplit

import httpx
import structlog

from rag_backend.modules.business_profile import (
    PublicationRefusedError,
    ensure_profile_can_publish,
)
from rag_backend.modules.linkedin.constants import (
    DOCUMENTS_URL,
    LINKEDIN_VERSION,
    LOG_UNKNOWN,
    POSTS_URL,
    UPLOAD_HOST,
    Problem,
)
from rag_backend.modules.linkedin.domain.little_text import little_text
from rag_backend.modules.linkedin.domain.models import (
    AnswerLostError,
    Connection,
    LinkedInProblemError,
    Material,
)
from rag_backend.modules.linkedin.infrastructure.answers import (
    DocumentAnswer,
    UploadAnswer,
    answer,
    checked,
)

logger = structlog.get_logger(__name__)

_POST_ADDRESS_HEADER = "x-restli-id"
_POST_ADDRESS = re.compile(r"^urn:li:(?:share|ugcPost):\d+$")
_READY = "AVAILABLE"
_FAILED = "PROCESSING_FAILED"
_LOOKS = 40
_LOOK_PAUSE_SECONDS = 3.0
_NEVER_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)


@dataclass(frozen=True)
class HttpChannel:
    """Hands over the document, waits for it, and posts it."""

    client: httpx.AsyncClient
    pause: Callable[[float], Awaitable[None]] = asyncio.sleep

    async def upload(self, connection: Connection, material: Material) -> str:
        """Hand over the document and wait until it can be posted; its address."""
        _ensure_may_publish()
        headers = _headers(connection)
        body = {"initializeUploadRequest": {"owner": _person(connection)}}
        try:
            started = await self.client.post(
                DOCUMENTS_URL,
                params={"action": "initializeUpload"},
                headers=headers,
                json=body,
            )
            place = answer(started, UploadAnswer).value
            await self._hand_over(place.address, connection, material)
            await self._wait_for(place.document, headers)
        except httpx.HTTPError:
            raise LinkedInProblemError(Problem.UNREACHABLE) from None
        return place.document

    async def post(
        self, connection: Connection, material: Material, document: str
    ) -> str:
        """Post it; the address of the post, or ``AnswerLostError``."""
        _ensure_may_publish()
        body = {
            "author": _person(connection),
            "commentary": little_text(material.text),
            "visibility": "PUBLIC",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
            "content": {"media": {"title": material.title, "id": document}},
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False,
        }
        try:
            response = await self.client.post(
                POSTS_URL, headers=_headers(connection), json=body
            )
        except _NEVER_SENT:
            raise LinkedInProblemError(Problem.UNREACHABLE) from None
        except httpx.HTTPError as error:
            logger.warning(LOG_UNKNOWN, error=type(error).__name__)
            raise AnswerLostError from None
        if response.is_server_error:
            logger.warning(LOG_UNKNOWN, status=response.status_code)
            raise AnswerLostError
        address = checked(response).headers.get(_POST_ADDRESS_HEADER, "")
        return address if _POST_ADDRESS.match(address) else ""

    async def _hand_over(
        self, address: str, connection: Connection, material: Material
    ) -> None:
        """Send the file, with the token, to LinkedIn and nowhere else."""
        if not _is_linkedin(address):
            raise LinkedInProblemError(Problem.REFUSED)
        headers = {
            "Authorization": f"Bearer {connection.token}",
            "Content-Type": "application/pdf",
        }
        checked(await self.client.put(address, headers=headers, content=material.pdf))

    async def _wait_for(self, document: str, headers: dict[str, str]) -> None:
        """LinkedIn reads the file before it can be posted."""
        for _ in range(_LOOKS):
            found = await self.client.get(
                f"{DOCUMENTS_URL}/{quote(document, safe='')}", headers=headers
            )
            status = answer(found, DocumentAnswer).status
            if status == _READY:
                return
            if status == _FAILED:
                break
            await self.pause(_LOOK_PAUSE_SECONDS)
        raise LinkedInProblemError(Problem.DOCUMENT_FAILED)


def _ensure_may_publish() -> None:
    """Checked again right before LinkedIn gets anything."""
    try:
        ensure_profile_can_publish()
    except PublicationRefusedError:
        raise LinkedInProblemError(Problem.MAY_NOT_PUBLISH) from None


def _person(connection: Connection) -> str:
    return f"urn:li:person:{connection.member.member_id}"


def _headers(connection: Connection) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {connection.token}",
        "Linkedin-Version": LINKEDIN_VERSION,
        "X-Restli-Protocol-Version": "2.0.0",
    }


def _is_linkedin(address: str) -> bool:
    parts = urlsplit(address)
    host = parts.hostname or ""
    trusted = host == UPLOAD_HOST or host.endswith(f".{UPLOAD_HOST}")
    return parts.scheme == "https" and trusted


__all__ = ["HttpChannel"]
