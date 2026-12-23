"""The last check before anything is sent to Instagram."""

from __future__ import annotations

from rag_backend.domain.constants.instagram_publish import HTTP_GET
from rag_backend.infrastructure.external.instagram_graph_error import (
    InstagramGraphError,
)
from rag_backend.modules.business_profile import (
    PublicationRefusedError,
    ensure_profile_can_publish,
)


def ensure_graph_write_allowed(method: str) -> None:
    """Fail a write, without a retry, when this deployment may not publish.

    A Graph error, so every publish job ends the attempt as it does for any other
    permanent failure. Reads are always allowed.
    """
    if method == HTTP_GET:
        return
    try:
        ensure_profile_can_publish()
    except PublicationRefusedError as exc:
        raise InstagramGraphError(
            status_code=0, error_code=exc.code, transient=False
        ) from exc


__all__ = ["ensure_graph_write_allowed"]
