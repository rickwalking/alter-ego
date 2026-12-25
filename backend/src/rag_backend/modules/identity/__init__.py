"""Identity bounded context (Generic) Phase 3 skeleton.

The identity context owns user accounts, authentication (login + JWT
issue/validate), and the password policy. This package follows the module
conventions (``docs/architecture/module-conventions.md``) and ADR-0009
(Domain Modular Monolith):

* per-module internal layers — ``domain/``, ``application/``,
  ``infrastructure/``, ``api/``;
* the **public-facade rule** — cross-module code imports ONLY from this
  package's public API (``public.py``, re-exported here);
* manual constructor injection via ``bootstrap_module`` (ADR-0009 §9);
* the Unit-of-Work boundary owned at the application layer.

Phase 3 is **behavior-preserving**: the ``UserRepository`` port and
the ``User``/``UserRole`` aggregate are *re-exported* from their legacy
locations (no physical move), JWT/bcrypt stay in ``infrastructure.auth``
(delegated, never reimplemented), and the role-check dependencies stay backed by
``api/middleware/auth.py`` (re-exported through this facade). Routes move behind
this facade later.

Cross-module consumers SHALL import from the facade only, e.g.::

    from rag_backend.modules.identity import UserService, LoginCommand
"""

from rag_backend.modules.identity.public import (
    AccessTokenView,
    AdminUserDeps,
    AdminUserHandler,
    AssignRoleCommand,
    AuthCommandDeps,
    AuthCommandHandler,
    AuthenticationDeps,
    AuthenticationService,
    ChangePasswordCommand,
    CompanyAdminError,
    CreatedUserView,
    CreateUserCommand,
    CreateUserInput,
    CurrentPasswordIncorrectError,
    DeleteUserCommand,
    DeleteUserInput,
    GetUserQuery,
    IdentityAdapters,
    IdentityServices,
    InactiveUserError,
    InvalidCredentialsError,
    InvalidRoleError,
    LastActiveAdminDeactivationError,
    LastAdminError,
    ListUsersQuery,
    LoginCommand,
    PasswordHasher,
    PasswordService,
    PasswordUnchangedError,
    SelfDeleteError,
    TokenIssuer,
    UpdateUserCommand,
    UpdateUserInput,
    User,
    UserAlreadyExistsError,
    UserListView,
    UserNotFoundError,
    UserRepository,
    UserRole,
    UserService,
    UserServiceDeps,
    UserView,
    bootstrap_module,
    get_optional_user,
    get_user_repo,
    require_admin,
    require_authenticated_user,
    require_editor_or_admin,
    require_owner_or_admin,
)

__all__ = [
    "AccessTokenView",
    "AdminUserDeps",
    "AdminUserHandler",
    "AssignRoleCommand",
    "AuthCommandDeps",
    "AuthCommandHandler",
    "AuthenticationDeps",
    "AuthenticationService",
    "ChangePasswordCommand",
    "CompanyAdminError",
    "CreateUserCommand",
    "CreateUserInput",
    "CreatedUserView",
    "CurrentPasswordIncorrectError",
    "DeleteUserCommand",
    "DeleteUserInput",
    "GetUserQuery",
    "IdentityAdapters",
    "IdentityServices",
    "InactiveUserError",
    "InvalidCredentialsError",
    "InvalidRoleError",
    "LastActiveAdminDeactivationError",
    "LastAdminError",
    "ListUsersQuery",
    "LoginCommand",
    "PasswordHasher",
    "PasswordService",
    "PasswordUnchangedError",
    "SelfDeleteError",
    "TokenIssuer",
    "UpdateUserCommand",
    "UpdateUserInput",
    "User",
    "UserAlreadyExistsError",
    "UserListView",
    "UserNotFoundError",
    "UserRepository",
    "UserRole",
    "UserService",
    "UserServiceDeps",
    "UserView",
    "bootstrap_module",
    "get_optional_user",
    "get_user_repo",
    "require_admin",
    "require_authenticated_user",
    "require_editor_or_admin",
    "require_owner_or_admin",
]
