"""Constrained strings used by business profile fields."""

from __future__ import annotations

from string import Formatter
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import AfterValidator, StringConstraints

_HTTPS = "https"
_CTA_FIELDS = frozenset({"handle"})
_ERR_URL = "must be an https URL with a host and no credentials"
_ERR_CTA = "may only contain the {handle} placeholder"


def _https_url(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme != _HTTPS or not parts.hostname or "@" in parts.netloc:
        raise ValueError(_ERR_URL)
    return value


def _cta_sentence(value: str) -> str:
    fields = {name for _, name, _, _ in Formatter().parse(value) if name is not None}
    if fields - _CTA_FIELDS:
        raise ValueError(_ERR_CTA)
    return value


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
ProfileKey = Annotated[
    str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{1,38}[a-z0-9]$")
]
Handle = Annotated[str, StringConstraints(pattern=r"^[a-z0-9._]{1,30}$")]
HostName = Annotated[
    str, StringConstraints(pattern=r"^(?:[a-z0-9-]+\.)+[a-z]{2,}$", max_length=253)
]
AssetName = Annotated[
    str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]*\.(?:svg|webp|png|jpg)$")
]
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-f]{6}$")]
HttpsUrl = Annotated[str, AfterValidator(_https_url)]
CtaSentence = Annotated[Text, AfterValidator(_cta_sentence)]
Locale = Literal["pt-BR", "en"]

__all__ = [
    "AssetName",
    "CtaSentence",
    "Handle",
    "HexColor",
    "HostName",
    "HttpsUrl",
    "Locale",
    "ProfileKey",
    "Text",
]
