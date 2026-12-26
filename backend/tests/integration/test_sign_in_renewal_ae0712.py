"""A person who is working stays signed in, through the real app.

Scenarios: ``tests/features/sign_in_renewal_ae0712.feature``.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie
from pathlib import Path

import jwt
import pytest
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import create_async_engine

from rag_backend.domain.constants import (
    JWT_ALGORITHM,
    JWT_CLAIM_SIGNED_IN_AT,
    JWT_CLAIM_TOKEN_VERSION,
    JWT_TYPE_AUTH,
)
from rag_backend.domain.models import User, UserRole
from rag_backend.infrastructure.config.settings import get_settings
from tests.integration.change_password_support import (
    CHANGE_URL,
    LOGOUT_URL,
    ME_URL,
    NEW_PASSWORD,
    OLD_PASSWORD,
    FlowEnv,
    app_over,
    change_body,
    seed_user,
    sign_in,
)

RENEW_URL = "/api/auth/renew"
EMAIL = "renew@integration.example.com"
COOKIE = "access_token"
HOUR = timedelta(hours=1)
MAXIMUM = timedelta(hours=12)
SLACK = 5.0

pytestmark = pytest.mark.integration


@asynccontextmanager
async def _env(tmp_path: Path) -> AsyncIterator[tuple[FlowEnv, User]]:
    """The app and an editor over a fresh SQLite file."""
    from rag_backend.infrastructure.database.config import Base

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'renew.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        async with app_over(engine) as env:
            yield env, await seed_user(EMAIL, UserRole.EDITOR)
    finally:
        await engine.dispose()


def _secret() -> str:
    return get_settings().secret_key.get_secret_value()


def _cookie(user: User, claims: dict[str, object]) -> dict[str, str]:
    """The cookie of a valid token of ``user`` with ``claims`` on top."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role.value,
        "type": JWT_TYPE_AUTH,
        JWT_CLAIM_TOKEN_VERSION: user.token_version,
        "iat": now,
        "exp": now + HOUR,
        **claims,
    }
    token = jwt.encode(payload, _secret(), algorithm=JWT_ALGORITHM)
    return {"Cookie": f"{COOKIE}={token}"}


def _signed_in(ago: timedelta) -> dict[str, object]:
    return {JWT_CLAIM_SIGNED_IN_AT: int((datetime.now(UTC) - ago).timestamp())}


def _claims(response: Response) -> dict[str, float]:
    claims = jwt.decode(response.cookies[COOKIE], _secret(), algorithms=[JWT_ALGORITHM])
    return {name: claims[name] for name in ("exp", JWT_CLAIM_SIGNED_IN_AT)}


def _attributes(response: Response) -> dict[str, str]:
    """The attributes of the session cookie, without its value."""
    cookie = SimpleCookie()
    cookie.load(response.headers["set-cookie"])
    morsel = cookie[COOKIE]
    return {key: str(morsel[key]) for key in morsel if morsel[key] != ""}


async def _renew(env: FlowEnv, headers: dict[str, str]) -> Response:
    async with env.client(headers) as client:
        return await client.post(RENEW_URL)


def _refused(response: Response) -> bool:
    return response.status_code == 401 and "set-cookie" not in response.headers


async def test_a_renewal_gives_another_hour(tmp_path: Path) -> None:
    # Scenario: A renewal gives the session another hour
    async with _env(tmp_path) as (env, user), env.client() as browser:
        login = await sign_in(browser, (EMAIL, OLD_PASSWORD))
        old = _cookie(
            user,
            {
                **_signed_in(timedelta(minutes=50)),
                "exp": datetime.now(UTC) + timedelta(minutes=10),
            },
        )
        renewed = await _renew(env, old)
        cookie = {"Cookie": f"{COOKIE}={renewed.cookies[COOKIE]}"}
        async with env.client(cookie) as after:
            me = await after.get(ME_URL)
    in_an_hour = (datetime.now(UTC) + HOUR).timestamp()
    assert (renewed.status_code, renewed.content) == (204, b"")
    assert _claims(renewed)["exp"] == pytest.approx(in_an_hour, abs=SLACK)
    assert _attributes(renewed) == _attributes(login)
    assert me.status_code == 200


async def test_a_renewal_stops_at_the_maximum(tmp_path: Path) -> None:
    # Scenario: A renewal never goes past 12 hours after the password
    # Scenario: Renewing again does not move the maximum
    claims = _signed_in(timedelta(hours=11, minutes=30))
    async with _env(tmp_path) as (env, user):
        first = await _renew(env, _cookie(user, claims))
        again = await _renew(env, {"Cookie": f"{COOKIE}={first.cookies[COOKIE]}"})
    began = claims[JWT_CLAIM_SIGNED_IN_AT]
    expected = {"exp": began + MAXIMUM.total_seconds(), JWT_CLAIM_SIGNED_IN_AT: began}
    assert _claims(first) == expected
    assert _claims(again) == expected


async def test_sessions_that_ended_are_refused(tmp_path: Path) -> None:
    # Scenario: After 12 hours the password is needed again
    # Scenario: 60 minutes without use end the sign-in
    async with _env(tmp_path) as (env, user):
        too_long = await _renew(env, _cookie(user, _signed_in(MAXIMUM)))
        idle = await _renew(
            env, _cookie(user, {"exp": datetime.now(UTC) - timedelta(seconds=1)})
        )
        unknown = await _renew(env, _cookie(user, {JWT_CLAIM_SIGNED_IN_AT: "soon"}))
    assert [_refused(each) for each in (too_long, idle, unknown)] == [True] * 3


async def test_a_token_from_before_renewals(tmp_path: Path) -> None:
    # Scenario: A token from before renewals counts from when it was issued
    issued = datetime.now(UTC) - timedelta(minutes=40)
    async with _env(tmp_path) as (env, user):
        renewed = await _renew(env, _cookie(user, {"iat": issued}))
    assert _claims(renewed)[JWT_CLAIM_SIGNED_IN_AT] == int(issued.timestamp())


async def _change(client: AsyncClient) -> Response:
    return await client.post(CHANGE_URL, json=change_body(OLD_PASSWORD, NEW_PASSWORD))


async def test_a_changed_password_ends_other_renewals(tmp_path: Path) -> None:
    # Scenario: A changed password ends the renewals of every other session
    # Scenario: A new password starts a new maximum time
    hours_ago = _signed_in(timedelta(hours=11))
    async with _env(tmp_path) as (env, user):
        async with env.client(_cookie(user, hours_ago)) as here:
            changed = await _change(here)
        other = await _renew(env, _cookie(user, hours_ago))
    assert _refused(other)
    now = datetime.now(UTC).timestamp()
    assert _claims(changed)[JWT_CLAIM_SIGNED_IN_AT] == pytest.approx(now, abs=SLACK)


async def test_a_deactivated_account_is_refused(tmp_path: Path) -> None:
    # Scenario: A deactivated account is refused a renewal
    from rag_backend.infrastructure.database.config import get_session_maker
    from rag_backend.infrastructure.database.user_repository import (
        PostgresUserRepository,
    )

    async with _env(tmp_path) as (env, user):
        user.is_active = False
        async with get_session_maker()() as session:
            await PostgresUserRepository(session).update(user)
            await session.commit()
        assert _refused(await _renew(env, _cookie(user, _signed_in(HOUR))))


async def test_nothing_to_renew_after_signing_out(tmp_path: Path) -> None:
    # Scenario: After signing out there is nothing to renew
    async with _env(tmp_path) as (env, _user), env.client() as browser:
        await sign_in(browser, (EMAIL, OLD_PASSWORD))
        await browser.post(LOGOUT_URL)
        assert _refused(await browser.post(RENEW_URL))
