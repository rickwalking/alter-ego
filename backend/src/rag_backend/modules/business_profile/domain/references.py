"""Check that a profile only selects parts this release ships."""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.domain.constants.visual_templates import (
    ETIQUETA_PALETTE,
    ETIQUETA_SHADES,
    TEMPLATE_ETIQUETA,
)
from rag_backend.modules.business_profile.constants import (
    AVAILABLE_COMPLIANCE_GATES,
    AVAILABLE_MODES,
    AVAILABLE_PROMPT_PACKS,
    AVAILABLE_SLOP_GATES,
    AVAILABLE_TEMPLATES,
    COMPLIANCE_NONE,
    ERR_MISSING_COLOR,
    ERR_MISSING_DISCLAIMER,
    ERR_MISSING_PART,
)
from rag_backend.modules.business_profile.domain.errors import BusinessProfileError
from rag_backend.modules.business_profile.domain.models import BusinessProfile


@dataclass(frozen=True)
class AvailableParts:
    """The parts a profile may select."""

    modes: frozenset[str] = AVAILABLE_MODES
    prompt_packs: frozenset[str] = AVAILABLE_PROMPT_PACKS
    templates: frozenset[str] = AVAILABLE_TEMPLATES
    slop_gates: frozenset[str] = AVAILABLE_SLOP_GATES
    compliance_gates: frozenset[str] = AVAILABLE_COMPLIANCE_GATES


def missing_parts(
    profile: BusinessProfile, parts: AvailableParts
) -> list[BusinessProfileError]:
    """One error per selected part that does not exist, in field order."""
    selected = [
        *(("editorial.modes", mode, parts.modes) for mode in profile.editorial.modes),
        ("editorial.prompt_pack", profile.editorial.prompt_pack, parts.prompt_packs),
        ("visual.template", profile.visual.template, parts.templates),
        ("gates.slop", profile.gates.slop, parts.slop_gates),
        ("gates.compliance", profile.gates.compliance, parts.compliance_gates),
    ]
    missing = [
        BusinessProfileError(profile.key, field, ERR_MISSING_PART.format(value=value))
        for field, value, available in selected
        if value not in available
    ]
    return [*missing, *_missing_disclaimer(profile), *_missing_colors(profile)]


def _missing_disclaimer(profile: BusinessProfile) -> list[BusinessProfileError]:
    """A profile whose claims are checked must also print its disclaimer."""
    gates = profile.gates
    if gates.compliance == COMPLIANCE_NONE or gates.footer_disclaimer is not None:
        return []
    return [
        BusinessProfileError(
            profile.key, "gates.footer_disclaimer", ERR_MISSING_DISCLAIMER
        )
    ]


def _missing_colors(profile: BusinessProfile) -> list[BusinessProfileError]:
    """The colors the profile's template draws with and the profile does not state."""
    visual = profile.visual
    if visual.template != TEMPLATE_ETIQUETA:
        return []
    needed = (
        ("visual.palette", ETIQUETA_PALETTE - visual.palette.keys()),
        ("visual.shades", ETIQUETA_SHADES - visual.shades.keys()),
    )
    return [
        BusinessProfileError(
            profile.key,
            field,
            ERR_MISSING_COLOR.format(template=visual.template, name=name),
        )
        for field, names in needed
        for name in sorted(names)
    ]


__all__ = ["AvailableParts", "missing_parts"]
