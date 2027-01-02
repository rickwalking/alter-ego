"""Names shared by the studio companies module."""

from __future__ import annotations

from datetime import timedelta

LIMIT_TIMEZONE = "America/Sao_Paulo"
INVITATION_LIFETIME = timedelta(days=7)
ALL_COMPANIES = "all"
"""The row that holds the ceiling of every company together."""

STUDIO_COMPANIES_TAG = "studio-companies"
PATH_COMPANIES = "/admin/companies"
PATH_COMPANY_LIMITS = "/admin/companies/{key}/limits"
PATH_COMPANY_INVITATION = "/admin/companies/{key}/invitation"
PATH_INVITATION_READ = "/invitations/read"
PATH_INVITATION_ACCEPT = "/invitations/accept"
PATH_COMPANY_CHOICES = "/business-profile/choices"
PATH_STUDIO_ANSWERS = "/business-profile/answers"
PATH_COMPANY_RUBRICS = "/business-profile/rubrics"
PATH_COMPANY_RUBRIC = "/business-profile/rubrics/{rubric_id}"
PATH_COMPANY_DOCUMENTS = "/business-profile/documents"
PATH_COMPANY_DOCUMENT = "/business-profile/documents/{document_id}"
RATE_LIMIT_INVITATION = "10/minute"
RATE_LIMIT_COMPANIES = "60/minute"
RATE_LIMIT_RUBRICS = "30/minute"
RATE_LIMIT_DOCUMENTS = "10/minute"

MOST_RUBRICS = 20
"""How many rubrics of its own a company may have at a time."""

KIND_PDF = "pdf"
DOCUMENT_KINDS = {".pdf": KIND_PDF, ".txt": "txt", ".md": "md", ".markdown": "md"}
BYTES_IN_MEGABYTE = 1024 * 1024
DOCUMENT_TITLE_CHARS = 120
MOST_DOCUMENTS_KEPT = 20
MOST_DOCUMENT_BYTES = 5 * BYTES_IN_MEGABYTE
"""What the proxy lets through on every path is 6 MB, the form around it included."""
MOST_DOCUMENT_PAGES = 200
MOST_DOCUMENT_CHARACTERS = 200_000
MOST_READING_SECONDS = 20

ERR_CAROUSELS_PER_DAY = "company_daily_limit_reached"
ERR_CAROUSELS_PER_MONTH = "company_monthly_limit_reached"
ERR_IMAGES_PER_DAY = "company_image_limit_reached"
ERR_REQUESTS_PER_DAY = "company_request_limit_reached"
ERR_ALL_COMPANIES = "companies_limit_reached"
ERR_PEOPLE = "company_people_limit_reached"
ERR_NO_AUTOPILOT = "company_autopilot_not_allowed"
ERR_INVITATION = "invitation_not_valid"
ERR_COMPANY_UNKNOWN = "company_unknown"
ERR_COMPANY_ENTERED = "company_already_entered"
ERR_INSURANCE_ASK_AGAIN = "company_insurance_ask_again"
ERR_NO_ANSWERS = "company_has_no_answers"
ERR_NOT_A_COMPANY = "only_a_company_has_these_rubrics"
ERR_RUBRICS = "company_rubric_limit_reached"
ERR_DOCUMENTS = "company_document_limit_reached"
ERR_DOCUMENT_UNKNOWN = "company_document_not_found"
ERR_DOCUMENT_TOO_LARGE = "company_document_too_large"
ERR_DOCUMENT_KIND = "company_document_kind_not_accepted"
ERR_DOCUMENT_TOO_LONG = "company_document_too_long"
ERR_DOCUMENT_UNREADABLE = "company_document_unreadable"
ERR_DOCUMENT_NO_TEXT = "company_document_without_text"
