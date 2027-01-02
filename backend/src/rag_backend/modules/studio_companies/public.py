"""Public facade of the studio companies bounded context.

Cross-module code imports only these symbols, also re-exported from the package. The
HTTP routers stay off the facade, as in the other modules.
"""

from rag_backend.modules.studio_companies.companies import OpenCompany, room_for_person
from rag_backend.modules.studio_companies.documents import company_passages
from rag_backend.modules.studio_companies.domain.errors import (
    AutopilotNotAllowedError,
    CompanyEnteredError,
    CompanyUnknownError,
    DocumentKindError,
    DocumentRefusedError,
    DocumentTooLargeError,
    DocumentUnknownError,
    InsuranceAskAgainError,
    InvitationNotValidError,
    LimitReachedError,
    NoAnswersError,
    PeopleLimitError,
    RubricUnknownError,
    StudioCompanyError,
)
from rag_backend.modules.studio_companies.domain.passages import (
    StoredText,
    Wanted,
    find_passages,
)
from rag_backend.modules.studio_companies.gate import open_for_admin, open_for_member
from rag_backend.modules.studio_companies.limits import (
    ensure_autopilot,
    may_use_autopilot,
    take_carousel,
    take_picture_request,
    take_request,
)

__all__ = [
    "AutopilotNotAllowedError",
    "CompanyEnteredError",
    "CompanyUnknownError",
    "DocumentKindError",
    "DocumentRefusedError",
    "DocumentTooLargeError",
    "DocumentUnknownError",
    "InsuranceAskAgainError",
    "InvitationNotValidError",
    "LimitReachedError",
    "NoAnswersError",
    "OpenCompany",
    "PeopleLimitError",
    "RubricUnknownError",
    "StoredText",
    "StudioCompanyError",
    "Wanted",
    "company_passages",
    "ensure_autopilot",
    "find_passages",
    "may_use_autopilot",
    "open_for_admin",
    "open_for_member",
    "room_for_person",
    "take_carousel",
    "take_picture_request",
    "take_request",
]
