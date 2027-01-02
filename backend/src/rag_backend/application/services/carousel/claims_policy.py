"""What a carousel's profile decides about its sources and claims when it starts."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from urllib.parse import urlsplit

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.application.services.carousel.editorial_distribution_pack import (
    load_carousel_project,
)
from rag_backend.domain.constants.carousel_workflow import SOURCE_TYPE_URL
from rag_backend.domain.constants.research_enrichment import SOURCE_TYPE_WEB_SEARCH
from rag_backend.domain.constants.workflow_state_fields import (
    CLAIM_RULES_FORBIDDEN,
    CLAIM_RULES_SET,
    CLAIM_RULES_SLOP,
    STATE_FIELD_CLAIM_RULES,
)
from rag_backend.modules.business_profile import (
    COMPLIANCE_LIFE_INSURANCE,
    GATE_BLOCKING,
    BusinessProfile,
    carousel_profile,
    documents_company,
    seed_sources,
)

_BARE_URL = re.compile(r"https?://\S+")
_HOST = re.compile(r"[a-z0-9.-]+")


def claim_rules_of(profile: BusinessProfile) -> dict[str, object] | None:
    """What to freeze in the state of a carousel of ``profile``; None without rules."""
    compliance, persona = profile.gates.compliance, profile.persona
    has_claims = compliance == COMPLIANCE_LIFE_INSURANCE
    blocks_slop = profile.gates.slop == GATE_BLOCKING
    if not has_claims and not blocks_slop:
        return None
    return {
        CLAIM_RULES_SET: compliance if has_claims else "",
        CLAIM_RULES_SLOP: blocks_slop,
        CLAIM_RULES_FORBIDDEN: list(persona.forbidden_phrases) if persona else [],
    }


def _is_allowed(url: str, domains: Sequence[str]) -> bool:
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    if _HOST.fullmatch(host) is None:
        return False
    return any(host == domain or host.endswith(f".{domain}") for domain in domains)


def _address(source: Mapping[str, str]) -> str | None:
    """The page ``source`` comes from; None for text the owner pasted.

    An address in the content is the one that gets read, whatever ``url`` says.
    """
    content = source.get("content", "").strip()
    if _BARE_URL.fullmatch(content):
        return content
    if source.get("source_type") == SOURCE_TYPE_URL:
        return source.get("url") or content
    if source.get("source_type") == SOURCE_TYPE_WEB_SEARCH:
        return source.get("url", "")
    return source.get("url") or None


def allowed_sources(
    profile: BusinessProfile, given: Sequence[dict[str, str]]
) -> list[dict[str, str]]:
    """The sources from the profile's allowed sites, and pasted text.

    Each page keeps its address, because reading it replaces the address with its text.
    A profile without an allowlist keeps what it was given, unchanged.
    """
    domains = profile.sources.allowed_domains
    if not domains:
        return list(given)
    kept: list[dict[str, str]] = []
    for source in given:
        address = _address(source)
        if address is None:
            kept.append(source)
        elif _is_allowed(address, domains):
            kept.append({**source, "url": address})
    return kept


@dataclass(frozen=True)
class ClaimsPolicy:
    """The source and claim rules of one carousel's profile; none without a profile.

    ``company`` is the one whose own documents the stored carousel may use, if any.
    """

    profile: BusinessProfile | None = None
    company: str | None = None

    def allowed(self, given: Sequence[dict[str, str]]) -> list[dict[str, str]]:
        """The given sources this carousel may read.

        Nothing was read yet, so a given ``url`` is only a claim and is dropped.
        """
        if self.profile is None or not self.profile.sources.allowed_domains:
            return list(given)
        named = [
            {key: value for key, value in source.items() if key != "url"}
            for source in given
        ]
        return allowed_sources(self.profile, named)

    def with_own_sources(self, read: Sequence[dict[str, str]]) -> list[dict[str, str]]:
        """The sources read, checked again after the web search, and the profile's own."""
        if self.profile is None:
            return list(read)
        return [*allowed_sources(self.profile, read), *seed_sources(self.profile)]

    def state_fields(self) -> dict[str, object]:
        """The rules to freeze in the carousel's state."""
        rules = None if self.profile is None else claim_rules_of(self.profile)
        return {} if rules is None else {STATE_FIELD_CLAIM_RULES: rules}


async def start_claims_policy(db: AsyncSession | None, project_id: str) -> ClaimsPolicy:
    """The policy of the carousel's own profile, as stored when it was created."""
    project = None if db is None else await load_carousel_project(db, project_id)
    if project is None:
        return ClaimsPolicy()
    return ClaimsPolicy(carousel_profile(project), documents_company(project))


__all__ = ["ClaimsPolicy", "allowed_sources", "claim_rules_of", "start_claims_policy"]
