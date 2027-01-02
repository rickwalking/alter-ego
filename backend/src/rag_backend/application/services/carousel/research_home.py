"""Where the readers of a carousel live, so that its research fits them.

A company writes for people in its own country: a page on the insurance of another
country explains rules its readers do not have. The personal studio writes about the
world and keeps pages from anywhere.
"""

from __future__ import annotations

from collections.abc import Sequence

from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.domain.models.research_judgement import Home
from rag_backend.domain.text_language import reads_as_english
from rag_backend.modules.business_profile import DEFAULT_BUSINESS_PROFILE_KEY

_HOMES = {"pt-BR": Home(country="Brazil", language="Brazilian Portuguese")}


def home_of(policy: ClaimsPolicy) -> Home | None:
    """The home of the company's readers, told by the first language of its profile."""
    profile = policy.profile
    if profile is None or profile.key == DEFAULT_BUSINESS_PROFILE_KEY:
        return None
    return _HOMES.get(profile.locales[0])


def home_first(
    pages: Sequence[dict[str, str]], home: Home | None
) -> list[dict[str, str]]:
    """``pages`` with those in English last, for readers of another language."""
    return sorted(pages, key=lambda page: is_abroad(page, home))


def is_abroad(page: dict[str, str], home: Home | None) -> bool:
    """Whether ``page`` is in English and its readers read another language."""
    return home is not None and reads_as_english(
        f"{page.get('title', '')}. {page.get('content', '')}"
    )


__all__ = ["home_first", "home_of", "is_abroad"]
