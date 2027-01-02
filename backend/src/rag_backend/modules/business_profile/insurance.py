"""The rules every insurance company gets, whoever set its studio up.

They are those of the shipped insurance profile, without what belongs to one broker.
"""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.modules.business_profile import bootstrap
from rag_backend.modules.business_profile.constants import INSURANCE_PROFILE_KEY
from rag_backend.modules.business_profile.domain.models import (
    ProfileGates,
    ProfileSources,
)


@dataclass(frozen=True)
class InsuranceRules:
    """The gates with the footer, the official sources and the banned phrases."""

    gates: ProfileGates
    sources: ProfileSources
    forbidden_phrases: tuple[str, ...]


def insurance_rules() -> InsuranceRules:
    """Read from the profile this release ships."""
    shipped = bootstrap.current_resolver().repository.get(INSURANCE_PROFILE_KEY)
    persona = shipped.persona
    return InsuranceRules(
        gates=shipped.gates,
        sources=shipped.sources,
        forbidden_phrases=() if persona is None else persona.forbidden_phrases,
    )


__all__ = ["InsuranceRules", "insurance_rules"]
