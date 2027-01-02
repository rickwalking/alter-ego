"""The pages a company's carousel rests on: the rule and neutral voices before sellers.

The judge says who stands behind each page. Nothing here knows a sector or a site: what
the company does comes from its own profile.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel.claims_policy import ClaimsPolicy
from rag_backend.application.services.carousel.research_home import is_abroad
from rag_backend.domain.constants.research_enrichment import MAX_WEB_SEARCH_RESULTS
from rag_backend.domain.models.research_judgement import Home, SourceFit
from rag_backend.domain.source_standing import (
    STANDING_KEY,
    SourceStanding,
    is_rival,
    standing_of,
)
from rag_backend.modules.business_profile import (
    DEFAULT_BUSINESS_PROFILE_KEY,
    VoiceMode,
)

_ORDER = list(SourceStanding)
_SOUND = frozenset({SourceStanding.PRIMARY, SourceStanding.NEUTRAL})
_ABOUT = "{name}: {does}"
_JOIN = "; "


def business_of(policy: ClaimsPolicy) -> str:
    """What the company that signs says it does; empty for a person."""
    profile = policy.profile
    if profile is None or profile.key == DEFAULT_BUSINESS_PROFILE_KEY:
        return ""
    if profile.identity.voice_mode is not VoiceMode.INSTITUTIONAL:
        return ""
    does = _JOIN.join(profile.editorial.topics)
    return _ABOUT.format(name=profile.display_name, does=does)


def _standing(position: int, fit: SourceFit) -> SourceStanding:
    """A source in two lists is the rival: no seller gets in as a neutral voice."""
    if position in fit.rivals:
        return SourceStanding.RIVAL
    if position in fit.primary:
        return SourceStanding.PRIMARY
    if position in fit.neutral:
        return SourceStanding.NEUTRAL
    return SourceStanding.OTHER


def pages_about(
    pages: Sequence[dict[str, str]], fit: SourceFit
) -> list[dict[str, str]]:
    """The pages about the topic, each with who stands behind it."""
    return [
        {**page, STANDING_KEY: _standing(position, fit).value}
        for position, page in enumerate(pages)
        if position in fit.about
    ]


def questions_left(fit: SourceFit, pages: Sequence[dict[str, str]]) -> tuple[str, ...]:
    """What is still worth a search: all of it, only the rule itself, or nothing."""
    sound = [page for page in pages if standing_of(page) in _SOUND]
    if len(sound) < MAX_WEB_SEARCH_RESULTS:
        return fit.questions
    return fit.questions[:1] if fit.is_ruled and not fit.primary else ()


@dataclass(frozen=True)
class Choice:
    """How many pages to keep, for readers of which home."""

    most: int
    home: Home | None

    def best(self, pages: Sequence[dict[str, str]]) -> list[dict[str, str]]:
        """The best pages; a rival only where nothing better fills the place."""

        def place(page: dict[str, str]) -> tuple[int, bool]:
            standing = standing_of(page) or SourceStanding.OTHER
            return _ORDER.index(standing), is_abroad(page, self.home)

        return sorted(pages, key=place)[: self.most]

    def better_than_rivals(
        self, pages: Sequence[dict[str, str]]
    ) -> list[dict[str, str]]:
        """The best pages for a person's question, and no rival beside another one."""
        others = [page for page in pages if not is_rival(page)]
        return self.best(others or pages)


__all__ = ["Choice", "business_of", "pages_about", "questions_left"]
