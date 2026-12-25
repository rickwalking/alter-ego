"""Users of a company, and carousels stored for one."""

from __future__ import annotations

from uuid import uuid4

from rag_backend.domain.models import User, UserRole
from rag_backend.infrastructure.auth import create_access_token
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import UserCompanyModel, UserModel
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.support.served_companies import TEST_COMPANY


async def admin_headers() -> dict[str, str]:
    name = f"admin-{uuid4().hex[:8]}@integration.test"
    return auth_headers_for(await create_test_user(name, UserRole.ADMIN))


async def company_user(company: str = TEST_COMPANY) -> User:
    """A user of ``company``, past the first change of password."""
    async with get_session_maker()() as session:
        model = UserModel(
            email=f"member-{uuid4().hex[:8]}@integration.test",
            full_name="Member",
            hashed_password="not-used-in-tests",
            role=UserRole.EDITOR.value,
            company=UserCompanyModel(company_key=company),
        )
        session.add(model)
        await session.commit()
        return model.to_entity()


def signed_in(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(get_settings(), user)}"}


async def stored_carousel(company: str | None, owner: User | None = None) -> str:
    async with get_session_maker()() as session:
        row = CarouselProjectModel(
            topic="t",
            audience="a",
            niche="n",
            business_profile_key=company,
            owner_id=str(owner.id) if owner else None,
        )
        session.add(row)
        await session.commit()
        return str(row.id)
