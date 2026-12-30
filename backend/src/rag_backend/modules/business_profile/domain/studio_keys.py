"""The names of a company that was created in the studio.

Its key is made by the server, so it is recognised without asking the database. Its
persona and rubric carry the key in their names: they are told apart from every other
row without a list, and two companies with one name never share them.
"""

from __future__ import annotations

import re
import secrets
import string

STUDIO_KEY_PREFIX = "c-"
STUDIO_ROW_PREFIX = "studio c-"
_RANDOM_LENGTH = 12
_ALPHABET = string.ascii_lowercase + string.digits
_KEY = re.compile(rf"{STUDIO_KEY_PREFIX}[a-z0-9]{{{_RANDOM_LENGTH}}}")
_ROW = re.compile(rf"studio (?P<key>{_KEY.pattern})", re.IGNORECASE)


def new_studio_key() -> str:
    """A key nobody can guess or choose."""
    chosen = "".join(secrets.choice(_ALPHABET) for _ in range(_RANDOM_LENGTH))
    return f"{STUDIO_KEY_PREFIX}{chosen}"


def is_studio_key(key: str) -> bool:
    """Whether the key has the form of a company created in the studio."""
    return _KEY.fullmatch(key) is not None


def studio_row_name(key: str) -> str:
    """The name of the company's own persona, and of its rubric."""
    return f"studio {key}"


def studio_key_of_row(name: str) -> str | None:
    """The company a persona or rubric of that name belongs to, if any."""
    found = _ROW.fullmatch(name.strip())
    return None if found is None else found["key"].lower()


__all__ = [
    "STUDIO_KEY_PREFIX",
    "STUDIO_ROW_PREFIX",
    "is_studio_key",
    "new_studio_key",
    "studio_key_of_row",
    "studio_row_name",
]
