"""Spot values that look like credentials before a profile is accepted."""

from __future__ import annotations

import re

_CREDENTIAL = re.compile(
    r"""
    (?:^|[^A-Za-z0-9])(?:sk|pk|rk|ghp|gho|xox[abpr]|glpat|EAA|AKIA|AIza)[-_]?[A-Za-z0-9_-]{16,}
    | (?:^|\s)eyJ[A-Za-z0-9_-]{8,}\.
    | (?:^|\s)\d{8,}:[A-Za-z0-9_-]{30,}
    | (?:^|\s)(?:Bearer|Basic)\s+[A-Za-z0-9+/_=.-]{12,}
    | -----BEGIN\ [A-Z ]*PRIVATE\ KEY-----
    | ^[A-Za-z0-9+/_=-]{40,}$
    | ://[^/\s:@]+:[^/\s@]+@
    """,
    re.VERBOSE,
)


def credential_field(value: object, path: str = "") -> str | None:
    """Dotted path of the first credential-like string in ``value``, or None."""
    if isinstance(value, str):
        return path if _CREDENTIAL.search(value) else None
    if isinstance(value, dict):
        children = [(f"{path}.{key}".strip("."), item) for key, item in value.items()]
    elif isinstance(value, list):
        children = [(f"{path}.{index}", item) for index, item in enumerate(value)]
    else:
        return None
    found = (credential_field(item, child) for child, item in children)
    return next((field for field in found if field is not None), None)


__all__ = ["credential_field"]
