"""Who may review a piece of content."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.roles import UserModel
from rag_backend.domain.constants.workflow_validation import ERR_REVIEWER_INVALID
from rag_backend.domain.models.user import UserRole
from rag_backend.modules.business_profile import chosen_company_key, works_as_member


def _works_here(company_key: str | None) -> bool:
    """Whether a user of that company belongs in the studio this request works in.

    The owner's administrators also work in a company they chose. Nobody of the
    owner's is offered to a company's own user.
    """
    if company_key is None:
        return not works_as_member()
    return company_key == chosen_company_key()


async def validate_reviewer_user(db: AsyncSession, reviewer_id: str) -> UserModel:
    """Ensure the reviewer exists, can review content and works in this studio.

    Anyone else gets the answer of an unknown id, so an id tells a company nothing
    about the owner's users.
    """
    reviewer = await db.get(UserModel, reviewer_id)
    if (
        reviewer is None
        or not reviewer.is_active
        or not _works_here(reviewer.company_key)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERR_REVIEWER_INVALID,
        )
    if reviewer.role not in {UserRole.ADMIN.value, UserRole.EDITOR.value}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERR_REVIEWER_INVALID,
        )
    return reviewer


__all__ = ["validate_reviewer_user"]
