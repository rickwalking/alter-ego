"""Whether a company the deployment serves may publish on a channel of its own.

``ensure_profile_can_publish`` guards the deployment's own channels and refuses every
carousel of a served company. This is the other door: it opens for a company's own
carousel only, and says nothing about the channel, which the company has to connect.

A company with claim rules passes here when its facts are complete. Its saved texts and
the insurer's approval are looked at right before the post, by whoever makes it.
"""

from __future__ import annotations

from rag_backend.modules.business_profile import bootstrap
from rag_backend.modules.business_profile.application.carousel_profile import (
    ProfiledCarousel,
)
from rag_backend.modules.business_profile.application.starter_review import (
    approval_state,
)
from rag_backend.modules.business_profile.constants import (
    COMPLIANCE_NONE,
    ERR_CLAIMS_UNCHECKED,
    ERR_INSURANCE_UNANSWERED,
    ERR_MADE_BEFORE,
    ERR_MADE_WITHOUT_RULES,
    FACT_APPROVER_NAME,
    FACT_APPROVER_ROLE,
    FACT_INSURER,
    FACT_REGISTRATION,
    FACT_STANDARD_TEXTS,
)
from rag_backend.modules.business_profile.domain.errors import (
    CarouselProfileError,
    InsuranceFactsMissingError,
    PublicationRefusedError,
)
from rag_backend.modules.business_profile.domain.models import (
    ApprovalState,
    BusinessProfile,
    InsuranceAnswer,
    InsurerApprover,
)
from rag_backend.modules.business_profile.domain.studio_keys import is_studio_key
from rag_backend.modules.business_profile.infrastructure.starter_kit_files import (
    starter_material,
)
from rag_backend.modules.business_profile.tenants import (
    carousel_company_key,
    is_tenant_carousel,
)


def has_claim_rules(profile: BusinessProfile) -> bool:
    """Whether its claims are checked, or somebody outside has to approve its texts."""
    gates = profile.gates
    return (
        gates.compliance != COMPLIANCE_NONE
        or gates.footer_disclaimer is not None
        or gates.approver is not None
        or profile.identity.broker_registration is not None
    )


def _standard_texts_approved(company: BusinessProfile) -> bool:
    """Whether the company approved the texts a listed profile ships.

    A company made in the studio has none: what it wrote itself is on its slides.
    """
    if is_studio_key(company.key):
        return True
    material = starter_material(company)
    return material is not None and approval_state(material) is ApprovalState.CURRENT


def _missing_facts(company: BusinessProfile) -> tuple[str, ...]:
    approver = company.gates.approver or InsurerApprover()
    stated = (
        (FACT_REGISTRATION, company.identity.broker_registration),
        (FACT_INSURER, approver.insurer),
        (FACT_APPROVER_NAME, approver.name),
        (FACT_APPROVER_ROLE, approver.role),
        (FACT_STANDARD_TEXTS, _standard_texts_approved(company)),
    )
    return tuple(name for name, value in stated if not value)


def _ensure_checkable(company: BusinessProfile) -> None:
    """Refuse a company with claim rules that cannot be checked or lacks a fact."""
    if missing := _missing_facts(company):
        raise InsuranceFactsMissingError(missing)
    if company.gates.compliance == COMPLIANCE_NONE:
        raise PublicationRefusedError(ERR_CLAIMS_UNCHECKED)


def ensure_company_may_publish(company: BusinessProfile) -> None:
    """Raise ``PublicationRefusedError`` unless the company may publish as it is now."""
    if company.gates.insurance is InsuranceAnswer.UNANSWERED:
        raise PublicationRefusedError(ERR_INSURANCE_UNANSWERED)
    if has_claim_rules(company):
        _ensure_checkable(company)
    if not company.publication.enabled:
        raise PublicationRefusedError


def _stored_profile(carousel: ProfiledCarousel) -> BusinessProfile:
    try:
        return bootstrap.carousel_profile(carousel)
    except CarouselProfileError as exc:
        raise PublicationRefusedError(exc.code) from exc


def ensure_carousel_may_go_out(
    carousel: ProfiledCarousel, company: BusinessProfile
) -> bool:
    """Raise ``PublicationRefusedError`` unless ``company`` may publish ``carousel``.

    The carousel must be the company's own, and both the company as it is now and the
    profile stored with the carousel must allow it. True when its claims have to be
    checked and the insurer has to approve it before it goes out.
    """
    if (
        not is_tenant_carousel(carousel)
        or carousel_company_key(carousel) != company.key
    ):
        raise PublicationRefusedError
    ensure_company_may_publish(company)
    stored = _stored_profile(carousel)
    is_checked = has_claim_rules(company)
    if is_checked and stored.gates.compliance != company.gates.compliance:
        raise PublicationRefusedError(ERR_MADE_WITHOUT_RULES)
    if not is_checked and has_claim_rules(stored):
        _ensure_checkable(company)
    if not stored.publication.enabled:
        raise PublicationRefusedError(ERR_MADE_BEFORE)
    return is_checked


__all__ = [
    "ensure_carousel_may_go_out",
    "ensure_company_may_publish",
    "has_claim_rules",
]
