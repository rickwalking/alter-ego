"""Seal the token of a company, bound to the company and the channel it is for."""

from __future__ import annotations

import json
from dataclasses import dataclass

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.autopilot.channel_tools import (
    CredentialDecryptError,
    FernetTokenCipher,
    encryption_key_usable,
)
from rag_backend.modules.company_channels.domain.errors import ChannelsOffError


@dataclass(frozen=True)
class Slot:
    """Whose token it is, and for what."""

    company: str
    channel: str


class Vault:
    """Seals and opens tokens with the key that protects the owner's own token."""

    def __init__(self, cipher: FernetTokenCipher) -> None:
        self._cipher = cipher

    def seal(self, slot: Slot, token: str) -> str:
        """The token, unreadable without the key and useless in another slot."""
        return self._cipher.encrypt(json.dumps([slot.company, slot.channel, token]))

    def open(self, slot: Slot, sealed: str) -> str | None:
        """The token; None when the key is another or it was sealed for another slot."""
        try:
            company, channel, token = json.loads(self._cipher.decrypt(sealed))
        except (CredentialDecryptError, ValueError):
            return None
        if (company, channel) != (slot.company, slot.channel):
            return None
        return str(token)


def vault_of(settings: Settings) -> Vault:
    """Raises ``ChannelsOffError`` when this installation has no usable key."""
    key = settings.credentials_encryption_key.get_secret_value()
    if not encryption_key_usable(key):
        raise ChannelsOffError
    return Vault(FernetTokenCipher(key))


__all__ = ["Slot", "Vault", "vault_of"]
