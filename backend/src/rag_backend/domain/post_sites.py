"""Sites whose pages are posts of anybody: videos, social networks and pin boards."""

from __future__ import annotations

_POST_SITES = frozenset({
    "dailymotion",
    "facebook",
    "instagram",
    "kwai",
    "pinterest",
    "threads",
    "tiktok",
    "twitter",
    "x",
    "youtu",
    "youtube",
})
_COUNTRY_ENDING = 2
_LONGEST_SECOND_LEVEL = 3


def shares_posts(site: str) -> bool:
    """Whether ``site`` is one of them, in any country or subdomain.

    The name is looked for right before the ending, so a site that only has it as a
    subdomain counts as itself.
    """
    parts = site.lower().split(".")
    has_country = (
        len(parts) > _COUNTRY_ENDING
        and len(parts[-_COUNTRY_ENDING]) <= _LONGEST_SECOND_LEVEL
        and parts[-_COUNTRY_ENDING] not in _POST_SITES
    )
    ending = _COUNTRY_ENDING if has_country else 1
    name = parts[-ending - 1] if len(parts) > ending else ""
    return name in _POST_SITES


__all__ = ["shares_posts"]
