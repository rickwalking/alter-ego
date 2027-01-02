"""Names shared by the business profile module."""

from __future__ import annotations

from rag_backend.domain.constants.content_mode import CONTENT_MODES
from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_BUSINESS_V1,
    PROMPT_PACK_BUSINESS_V2,
    PROMPT_PACK_BUSINESS_V3,
    PROMPT_PACK_BUSINESS_V4,
    PROMPT_PACK_BUSINESS_V5,
    PROMPT_PACK_BUSINESS_V6,
    PROMPT_PACK_LEGACY,
    PROMPT_PACK_STUDIO_V1,
    PROMPT_PACK_STUDIO_V2,
    PROMPT_PACK_STUDIO_V3,
)
from rag_backend.domain.constants.visual_templates import (
    TEMPLATE_ETIQUETA,
    TEMPLATE_NEON_SHELL,
)

DEFAULT_BUSINESS_PROFILE_KEY = "pedro"

INSURANCE_PROFILE_KEY = "seguros-de-vida"
"""The shipped profile whose insurance rules every insurance company gets."""

GATE_OFF = "off"
GATE_BLOCKING = "blocking"
COMPLIANCE_NONE = "none"
COMPLIANCE_LIFE_INSURANCE = "life_insurance/v1"
SEED_SOURCE_TYPE = "profile_seed"
DOCUMENTS_UNUSED = "unused"

AVAILABLE_MODES: frozenset[str] = CONTENT_MODES
AVAILABLE_PROMPT_PACKS: frozenset[str] = frozenset({
    PROMPT_PACK_LEGACY,
    PROMPT_PACK_BUSINESS_V1,
    PROMPT_PACK_BUSINESS_V2,
    PROMPT_PACK_BUSINESS_V3,
    PROMPT_PACK_BUSINESS_V4,
    PROMPT_PACK_BUSINESS_V5,
    PROMPT_PACK_BUSINESS_V6,
    PROMPT_PACK_STUDIO_V1,
    PROMPT_PACK_STUDIO_V2,
    PROMPT_PACK_STUDIO_V3,
})
AVAILABLE_TEMPLATES: frozenset[str] = frozenset({
    TEMPLATE_NEON_SHELL,
    TEMPLATE_ETIQUETA,
})
AVAILABLE_SLOP_GATES: frozenset[str] = frozenset({GATE_OFF, GATE_BLOCKING})
AVAILABLE_COMPLIANCE_GATES: frozenset[str] = frozenset({
    COMPLIANCE_NONE,
    COMPLIANCE_LIFE_INSURANCE,
})

PATH_BUSINESS_PROFILE = "/business-profile"
COOKIE_CHOSEN_COMPANY = "studio_company"
"""The company an administrator chose in the dashboard, which also reads it."""
BUSINESS_PROFILE_TAG = "business-profile"

ERR_CREDENTIAL = "looks like a credential; profiles never hold secrets"
ERR_KEY_MISMATCH = "must equal the file name"
ERR_NOT_YAML = "is not a valid YAML mapping"
ERR_UNKNOWN_PROFILE = "no profile with this key"
ERR_MISSING_PART = "{value!r} does not exist in this release"
ERR_MISSING_DISCLAIMER = "a profile with claim rules needs a disclaimer line"
ERR_TOPIC_UNSOURCED = "topic {title!r} has no stored source passage"
ERR_NO_STARTER_KIT = "this profile has no starter kit"
ERR_NOT_APPROVED = "publishing needs the company's approval of the current text"
ERR_NO_REGISTRATION = "publishing needs the broker's registration number"
ERR_NO_RECHECK = (
    "a profile with claim rules cannot publish until the saved copy is checked again "
    "right before publishing"
)
ERR_MISSING_COLOR = "the {template} template needs the color {name!r}"
ERR_TENANTS_OF_COMPANY = "only the personal deployment may serve more companies"
ERR_TENANT_REPEATED = "{value!r} is listed twice or is the deployment's own profile"
ERR_TENANT_NAMES = "two served companies share a persona or rubric name"
ERR_DRAFT_REFUSED = "a draft profile cannot serve this deployment"
ERR_SNAPSHOT_KEY = "the stored key and the stored profile disagree"
ERR_SNAPSHOT_MISSING = "a carousel with a profile key has no stored profile"
ERR_SNAPSHOT_CHANGED = "the stored profile does not match its content hash"
ERR_SNAPSHOT_SHAPE = "this release cannot read the stored profile"

SNAPSHOT_HASH = "content_hash"
SNAPSHOT_PROFILE = "profile"

ERR_FOREIGN_PROFILE = "carousel_profile_not_served_here"
ERR_COMPANY_CHOICE_REFUSED = "company_choice_not_allowed"
ERR_COMPANY_NOT_SERVED = "company_not_served_here"
ERR_NOT_IN_COMPANY = "not_available_in_company"
ERR_COMPANY_PAUSED = "company_paused"
ERR_PUBLICATION_REFUSED = "profile_publication_not_allowed"
ERR_CLAIMS_UNCHECKED = "company_claims_need_a_check"
ERR_MADE_BEFORE = "carousel_made_before_publishing"
ERR_MADE_WITHOUT_RULES = "carousel_made_without_insurance_rules"
ERR_INSURANCE_UNANSWERED = "company_insurance_unanswered"
ERR_INSURANCE_AGAIN = "company_insurance_ask_again"
ERR_FACTS_MISSING = "company_insurance_facts_missing"
FACT_REGISTRATION = "registration"
FACT_INSURER = "insurer"
FACT_APPROVER_NAME = "approver_name"
FACT_APPROVER_ROLE = "approver_role"
FACT_STANDARD_TEXTS = "standard_texts"
EVENT_PUBLICATION_REFUSED = "publication.refused"
AGGREGATE_PUBLICATION = "publication"
ERR_AVATAR_MISSING = "carousel_avatar_missing"
ERR_UNUSABLE_SNAPSHOT = "carousel_profile_snapshot_unusable"
ERR_PICTURES_NOT_A_CHOICE = "pictures_not_a_choice_in_this_studio"
ERR_DESIGN_TAKES_NO_PICTURES = "design_takes_no_pictures"
ERR_COVER_NOT_A_CHOICE = "cover_not_a_choice_in_this_studio"
ERR_COVER_GONE = "cover_picture_gone"
ERR_MODE_NOT_OFFERED = "content_mode_not_offered_by_profile"
