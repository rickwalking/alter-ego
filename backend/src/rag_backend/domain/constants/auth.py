"""Authentication & authorization constants."""

ROLE_ADMIN = "admin"
ROLE_EDITOR = "editor"
VALID_ROLES: set[str] = {ROLE_ADMIN, ROLE_EDITOR}

MIN_PASSWORD_LENGTH = 12
FULL_NAME_MAX_LENGTH = 255

JWT_ALGORITHM = "HS256"
JWT_TYPE_AUTH = "auth"
JWT_TYPE_ANON = "anon"
JWT_CLAIM_TOKEN_VERSION = "tv"
JWT_CLAIM_COMPANY = "company"
JWT_CLAIM_SIGNED_IN_AT = "auth_time"
"""When the password was entered. A renewed token keeps it."""
JWT_CLAIM_ISSUED_AT = "iat"
TOKEN_VERSION_BEFORE_VERSIONING = 0
SIGN_IN_MAX_HOURS = 12
"""The longest a sign-in lasts after the password, however active the person is."""

COOKIE_ACCESS_TOKEN = "access_token"
COOKIE_ANON_TOKEN = "anon_token"
