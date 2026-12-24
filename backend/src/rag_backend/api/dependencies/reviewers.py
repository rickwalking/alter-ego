"""Who may review a piece of content."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.roles import UserModel
from rag_backend.domain.constants.workflow_validation import ERR_REVIEWER_INVALID
from rag_backend.domain.models.user import UserRole
from rag_backend.modules.business_profile import works_as_member


def _may_review(reviewer: UserModel, company: str | None) -> bool:
    """Whether the reviewer may be given content of ``company``; None is the owner's.

    A company's content goes to its own people or to an administrator. Nobody of the
    owner's is offered to a company's own user.
    """
    if reviewer.company_key is not None:
        return reviewer.company_key == company
    if works_as_member():
        return False
    return company is None or reviewer.role == UserRole.ADMIN.value


async def validate_reviewer_user(
    db: AsyncSession, reviewer_id: str, company: str | None = None
) -> UserModel:
    """Ensure the reviewer exists, can review content and belongs to its company.

    Anyone else gets the answer of an unknown id, so an id tells a company nothing
    about the owner's users.
    """
    reviewer = await db.get(UserModel, reviewer_id)
    if reviewer is None or not reviewer.is_active or not _may_review(reviewer, company):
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
