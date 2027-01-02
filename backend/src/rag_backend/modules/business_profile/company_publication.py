"""Whether a company the deployment serves may publish on a channel of its own.

``ensure_profile_can_publish`` guards the deployment's own channels and refuses every
carousel of a served company. This is the other door: it opens for a company's own
carousel only, and says nothing about the channel, which the company has to connect.
"""

from __future__ import annotations

from rag_backend.modules.business_profile import bootstrap
from rag_backend.modules.business_profile.application.carousel_profile import (
    ProfiledCarousel,
)
from rag_backend.modules.business_profile.constants import (
    COMPLIANCE_NONE,
    ERR_CLAIMS_UNCHECKED,
    ERR_MADE_BEFORE,
)
from rag_backend.modules.business_profile.domain.errors import (
    CarouselProfileError,
    PublicationRefusedError,
)
from rag_backend.modules.business_profile.domain.models import BusinessProfile
from rag_backend.modules.business_profile.tenants import (
    carousel_company_key,
    is_tenant_carousel,
)


def _has_claim_rules(profile: BusinessProfile) -> bool:
    """Whether its claims are checked, or somebody outside has to approve its texts.

    Nothing checks the saved texts again right before publishing, so such a profile does
    not publish, whatever else it says.
    """
    return (
        profile.gates.compliance != COMPLIANCE_NONE
        or profile.gates.footer_disclaimer is not None
        or profile.identity.broker_registration is not None
    )


def ensure_company_may_publish(company: BusinessProfile) -> None:
    """Raise ``PublicationRefusedError`` unless the company may publish as it is now."""
    if _has_claim_rules(company):
        raise PublicationRefusedError(ERR_CLAIMS_UNCHECKED)
    if not company.publication.enabled:
        raise PublicationRefusedError


def ensure_carousel_may_go_out(
    carousel: ProfiledCarousel, company: BusinessProfile
) -> None:
    """Raise ``PublicationRefusedError`` unless ``company`` may publish ``carousel``.

    The carousel must be the company's own, and both the company as it is now and the
    profile stored with the carousel must allow it.
    """
    if (
        not is_tenant_carousel(carousel)
        or carousel_company_key(carousel) != company.key
    ):
        raise PublicationRefusedError
    ensure_company_may_publish(company)
    try:
        stored = bootstrap.carousel_profile(carousel)
    except CarouselProfileError as exc:
        raise PublicationRefusedError(exc.code) from exc
    if _has_claim_rules(stored):
        raise PublicationRefusedError(ERR_CLAIMS_UNCHECKED)
    if not stored.publication.enabled:
        raise PublicationRefusedError(ERR_MADE_BEFORE)


__all__ = ["ensure_carousel_may_go_out", "ensure_company_may_publish"]
