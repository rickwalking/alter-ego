"""The companies that work in this studio, listed in the settings or created here."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.modules.business_profile import (
    BusinessProfile,
    CompanyNotServedError,
    CompanyPausedError,
    checked_choice,
    checked_member_company,
    follow_studio_profile,
    is_studio_key,
    served_companies,
    serves_companies,
)
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.errors import (
    NoAnswersError,
    PeopleLimitError,
)
from rag_backend.modules.studio_companies.domain.profile import (
    ensure_answer_fits,
    studio_profile,
)
from rag_backend.modules.studio_companies.infrastructure.rows import (
    answers_of,
    people_of,
    stored_company,
    stored_profiles,
)
from rag_backend.modules.studio_companies.limits import company_limits


@dataclass(frozen=True)
class OpenCompany:
    """The company to work as; ``profile`` only when it is not a file."""

    key: str
    profile: BusinessProfile | None = None


async def _created_here(session: AsyncSession, key: str) -> OpenCompany:
    row = await stored_company(session, key) if serves_companies() else None
    if row is None:
        raise CompanyNotServedError
    return OpenCompany(key, studio_profile(key, answers_of(row)))


async def chosen_by_admin(session: AsyncSession, key: str) -> OpenCompany | None:
    """The company an administrator chose; None for the deployment's own profile.

    An administrator also opens a paused company. Raises ``CompanyNotServedError`` for
    a company that does not work here.
    """
    if is_studio_key(key):
        return await _created_here(session, key)
    chosen = checked_choice(key)
    return None if chosen is None else OpenCompany(chosen)


async def company_of_member(session: AsyncSession, key: str) -> OpenCompany:
    """The company of one of its own people.

    Raises ``CompanyNotServedError`` when it no longer works here, and
    ``CompanyPausedError`` while the owner paused it.
    """
    if is_studio_key(key):
        company = await _created_here(session, key)
    else:
        company = OpenCompany(checked_member_company(key))
    if (await company_limits(session, key)).paused:
        raise CompanyPausedError
    return company


async def studio_choices(session: AsyncSession) -> list[BusinessProfile]:
    """The deployment's own profile, then every company, the listed ones first."""
    created = await stored_profiles(session) if serves_companies() else []
    return [*served_companies(), *created]


async def room_for_person(session: AsyncSession, key: str) -> None:
    """Refuse one more person when the company has all it may have.

    Raises ``CompanyNotServedError`` for a company that does not work here.
    """
    if is_studio_key(key):
        await _created_here(session, key)
    else:
        checked_member_company(key)
    most = (await company_limits(session, key)).people
    if most is not None and (await people_of(session)).get(key, 0) >= most:
        raise PeopleLimitError


async def answers_for(session: AsyncSession, key: str) -> StudioAnswers:
    """What the studio was set up with; a listed company raises ``NoAnswersError``."""
    row = await stored_company(session, key)
    if row is None:
        raise NoAnswersError
    return answers_of(row)


async def change_answers(
    session: AsyncSession, key: str, answers: StudioAnswers
) -> None:
    """Set the studio up again; the caller commits.

    Carousels made before keep the look and the voice they were made with.
    """
    row = await stored_company(session, key)
    if row is None:
        raise NoAnswersError
    ensure_answer_fits(answers)
    row.answers = answers.model_dump(mode="json")
    await follow_studio_profile(session, studio_profile(key, answers))
    await session.flush()


__all__ = [
    "OpenCompany",
    "answers_for",
    "change_answers",
    "chosen_by_admin",
    "company_of_member",
    "room_for_person",
    "studio_choices",
]
