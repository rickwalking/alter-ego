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
RATE_LIMIT_INVITATION = "10/minute"
RATE_LIMIT_COMPANIES = "60/minute"
RATE_LIMIT_RUBRICS = "30/minute"

MOST_RUBRICS = 20
"""How many rubrics of its own a company may have at a time."""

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
ERR_NO_ANSWERS = "company_has_no_answers"
ERR_NOT_A_COMPANY = "only_a_company_has_these_rubrics"
ERR_RUBRICS = "company_rubric_limit_reached"
