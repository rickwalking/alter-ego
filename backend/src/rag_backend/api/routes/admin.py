"""Admin API routes for user management — thin adapters over the identity facade.

Each endpoint parses the HTTP request into an identity admin command, delegates
to the request-scoped :class:`IdentityServices` facade (resolved via the
``get_identity_service`` DI provider at the edge — never the global DI container
or a concrete user repository here), and maps the handler's view/typed errors
back onto the HTTP response/status. User writes commit through the facade's Unit
of Work (the single commit owner, ADR-0009 §9); these routes never call
``db.commit()``.

Status codes, response shapes, bcrypt, and the last-admin / self-delete guards
are byte-identical to the pre-refactor routes: bcrypt still comes from
the UNCHANGED ``infrastructure.auth`` via the identity adapters, and the legacy
HTTP messages are formatted here from the handler's typed domain errors. The
409 bodies also carry a stable ``code`` next to the legacy ``detail`` (additive),
so a client can translate the message without matching the English text.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field, StringConstraints
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import (
    ERR_CODE_COMPANY_ADMIN,
    ERR_CODE_COMPANY_UNKNOWN,
    ERR_CODE_LAST_ADMIN,
    ERR_CODE_SELF_DELETE,
    ERR_CODE_USER_EMAIL_EXISTS,
    ERR_COMPANY_UNKNOWN,
    ERR_LAST_ACTIVE_ADMIN_DEACTIVATE,
    ERR_LAST_ADMIN_DEMOTE,
)
from rag_backend.api.dependencies import require_admin
from rag_backend.api.dependencies.auth import get_request_session
from rag_backend.api.dependencies.identity import get_identity_service
from rag_backend.api.middleware.coded_error_handler import CodedHTTPException
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.schemas.coded_error import CodedErrorResponse
from rag_backend.domain.constants import MIN_PASSWORD_LENGTH
from rag_backend.domain.constants.auth import FULL_NAME_MAX_LENGTH, VALID_ROLES
from rag_backend.modules.business_profile import CompanyNotServedError
from rag_backend.modules.identity import (
    CompanyAdminError,
    CreateUserInput,
    DeleteUserInput,
    IdentityServices,
    InvalidRoleError,
    LastActiveAdminDeactivationError,
    LastAdminError,
    SelfDeleteError,
    UpdateUserInput,
    User,
    UserAlreadyExistsError,
    UserListView,
    UserNotFoundError,
    UserView,
)
from rag_backend.modules.studio_companies import room_for_person

router = APIRouter(prefix="/admin/users", tags=["admin"])


class CreateUserRequest(BaseModel):
    """Request body for creating a user.

    ``company`` is the key of the one company the user works for, among those this
    installation serves besides its own; left out, the user is the installation's.
    """

    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    role: str = Field(default="editor")
    password: str | None = Field(None, min_length=MIN_PASSWORD_LENGTH)
    company: str | None = Field(None, max_length=64)


class UpdateUserRequest(BaseModel):
    """Request body for updating a user (every field optional).

    ``full_name`` is stripped of surrounding whitespace, then must be 1 to 255
    characters (else 422); omitting it leaves the name unchanged. There is no
    email field: the email is fixed, so a sent ``email`` is ignored.
    """

    role: str | None = None
    is_active: bool | None = None
    full_name: (
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True, min_length=1, max_length=FULL_NAME_MAX_LENGTH
            ),
        ]
        | None
    ) = None


class UserResponse(BaseModel):
    """Response body for user."""

    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: str
    company: str | None = None


class UserListResponse(BaseModel):
    """Response body for list of users."""

    items: list[UserResponse]
    total: int


class CreateUserResponse(BaseModel):
    """Response body for created user with temporary password."""

    id: str
    email: str
    temp_password: str | None = None


class ResetPasswordResponse(BaseModel):
    """Response body for password reset."""

    temp_password: str


def _invalid_role(exc: InvalidRoleError) -> HTTPException:
    """Map an invalid-role domain error to the legacy 422 response."""
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=f"Invalid role: {exc.role}. Must be one of {sorted(VALID_ROLES)}",
    )


def _company_admin(exc: CompanyAdminError) -> CodedHTTPException:
    """Map a company's user who would be an administrator to a 409."""
    return CodedHTTPException(
        status.HTTP_409_CONFLICT, str(exc), ERR_CODE_COMPANY_ADMIN
    )


async def _company_with_room(session: AsyncSession, key: str | None) -> str | None:
    """The company to create the user in; 422 when it is not served here.

    A company with all the people it may have is refused with 409.
    """
    if key is None:
        return None
    try:
        await room_for_person(session, key)
    except CompanyNotServedError as exc:
        raise CodedHTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ERR_COMPANY_UNKNOWN,
            ERR_CODE_COMPANY_UNKNOWN,
        ) from exc
    return key


def _not_found(user_id: UUID) -> HTTPException:
    """Map a missing-user domain error to the legacy 404 response."""
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"User with id {user_id} not found",
    )


def _to_response(view: UserView) -> UserResponse:
    """Map an identity user view onto the legacy user response shape."""
    return UserResponse(
        id=str(view.id),
        email=view.email,
        full_name=view.full_name,
        role=view.role,
        is_active=view.is_active,
        created_at=view.created_at.isoformat(),
        company=view.company_key,
    )


def _to_list_response(listing: UserListView) -> UserListResponse:
    """Map an identity user-list view onto the legacy list response shape."""
    return UserListResponse(
        items=[_to_response(item) for item in listing.items],
        total=listing.total,
    )


@router.get(
    "",
    response_model=UserListResponse,
    responses={
        403: {"description": "Admin access required"},
    },
)
@limiter.limit("30/minute")
async def list_users(
    request: Request,
    admin: Annotated[User, Depends(require_admin)],
    service: Annotated[IdentityServices, Depends(get_identity_service)],
) -> UserListResponse:
    """List all users. Admin only."""
    return _to_list_response(await service.admin.list_users())


@router.post(
    "",
    response_model=CreateUserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        403: {"description": "Admin access required"},
        409: {
            "model": CodedErrorResponse,
            "description": (
                "User already exists (code user_email_exists), or a company's user"
                " as an administrator (code company_admin), or a company with all the"
                " people it may have (code company_people_limit_reached)"
            ),
        },
    },
)
@limiter.limit("10/minute")
async def create_user(
    request: Request,
    body: CreateUserRequest,
    admin: Annotated[User, Depends(require_admin)],
    service: Annotated[IdentityServices, Depends(get_identity_service)],
    session: Annotated[AsyncSession, Depends(get_request_session)],
) -> CreateUserResponse:
    """Create a new user. Admin only.

    If password is not provided, a secure temporary password is generated.
    The new user must change the password at the first sign-in.
    """
    try:
        created = await service.admin.create(
            CreateUserInput(
                email=body.email,
                full_name=body.full_name,
                role=body.role,
                password=body.password,
                company_key=await _company_with_room(session, body.company),
            )
        )
    except CompanyAdminError as exc:
        raise _company_admin(exc) from exc
    except InvalidRoleError as exc:
        raise _invalid_role(exc) from exc
    except UserAlreadyExistsError as exc:
        raise CodedHTTPException(
            status.HTTP_409_CONFLICT,
            f"User with email {body.email} already exists",
            ERR_CODE_USER_EMAIL_EXISTS,
        ) from exc

    return CreateUserResponse(
        id=str(created.id),
        email=created.email,
        temp_password=created.temp_password,
    )


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    responses={
        403: {"description": "Admin access required"},
        404: {"description": "User not found"},
        409: {
            "model": CodedErrorResponse,
            "description": (
                "Cannot demote or deactivate the last active admin (code last_admin),"
                " or make a company's user an administrator (code company_admin)"
            ),
        },
    },
)
@limiter.limit("20/minute")
async def update_user(
    request: Request,
    user_id: UUID,
    body: UpdateUserRequest,
    admin: Annotated[User, Depends(require_admin)],
    service: Annotated[IdentityServices, Depends(get_identity_service)],
) -> UserResponse:
    """Update a user. Admin only."""
    try:
        updated = await service.admin.update(
            UpdateUserInput(
                user_id=user_id,
                role=body.role,
                is_active=body.is_active,
                full_name=body.full_name,
            )
        )
    except InvalidRoleError as exc:
        raise _invalid_role(exc) from exc
    except UserNotFoundError as exc:
        raise _not_found(user_id) from exc
    except CompanyAdminError as exc:
        raise _company_admin(exc) from exc
    except LastActiveAdminDeactivationError as exc:
        raise CodedHTTPException(
            status.HTTP_409_CONFLICT,
            ERR_LAST_ACTIVE_ADMIN_DEACTIVATE,
            ERR_CODE_LAST_ADMIN,
        ) from exc
    except LastAdminError as exc:
        raise CodedHTTPException(
            status.HTTP_409_CONFLICT,
            ERR_LAST_ADMIN_DEMOTE,
            ERR_CODE_LAST_ADMIN,
        ) from exc

    return _to_response(updated)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        403: {"description": "Admin access required"},
        404: {"description": "User not found"},
        409: {
            "model": CodedErrorResponse,
            "description": (
                "Cannot delete last admin or self (code last_admin or self_delete)"
            ),
        },
    },
)
@limiter.limit("20/minute")
async def delete_user(
    request: Request,
    user_id: UUID,
    admin: Annotated[User, Depends(require_admin)],
    service: Annotated[IdentityServices, Depends(get_identity_service)],
) -> None:
    """Delete a user. Admin only."""
    try:
        await service.admin.delete(
            DeleteUserInput(user_id=user_id, requested_by=admin.id)
        )
    except SelfDeleteError as exc:
        raise CodedHTTPException(
            status.HTTP_409_CONFLICT,
            "Cannot delete your own account",
            ERR_CODE_SELF_DELETE,
        ) from exc
    except UserNotFoundError as exc:
        raise _not_found(user_id) from exc
    except LastAdminError as exc:
        raise CodedHTTPException(
            status.HTTP_409_CONFLICT,
            "Cannot delete the last admin",
            ERR_CODE_LAST_ADMIN,
        ) from exc


@router.post(
    "/{user_id}/reset-password",
    response_model=ResetPasswordResponse,
    responses={
        403: {"description": "Admin access required"},
        404: {"description": "User not found"},
    },
)
@limiter.limit("10/minute")
async def reset_password(
    request: Request,
    user_id: UUID,
    admin: Annotated[User, Depends(require_admin)],
    service: Annotated[IdentityServices, Depends(get_identity_service)],
) -> ResetPasswordResponse:
    """Reset a user's password. Admin only.

    Generates a new temporary password for the user.
    """
    try:
        temp_password = await service.admin.reset_password(user_id)
    except UserNotFoundError as exc:
        raise _not_found(user_id) from exc

    return ResetPasswordResponse(temp_password=temp_password)
