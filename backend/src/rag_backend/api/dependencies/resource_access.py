"""Resource ownership checks for API routes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import NoReturn, TypedDict
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.constants import ERR_CAROUSEL_NOT_FOUND, ERR_CONVERSATION_NOT_FOUND
from rag_backend.api.dependencies.conversation_caller import ConversationCaller
from rag_backend.domain.constants.access_control import ERR_ACCESS_DENIED_NOT_OWNER
from rag_backend.domain.constants.blog_ai import ERR_BLOG_POST_NOT_FOUND
from rag_backend.domain.constants.blog_post import BlogPostStatus
from rag_backend.domain.constants.workflow_events import (
    AGGREGATE_TYPE_BLOG_POST,
    AGGREGATE_TYPE_PROJECT,
)
from rag_backend.domain.constants.workflow_validation import (
    CONTENT_TYPE_BLOG_POST,
    CONTENT_TYPE_CAROUSEL,
    ERR_BLOG_INVALID_STATUS,
    ERR_INVALID_CONTENT_TYPE,
    ERR_NOT_ASSIGNED_REVIEWER,
    ERR_REVIEWER_ASSIGNMENT_UNSUPPORTED,
    ERR_REVIEWER_INVALID,
    ERR_WORKFLOW_FIELD_IMMUTABLE,
    WORKFLOW_IMMUTABLE_UPDATE_FIELDS,
)
from rag_backend.domain.models import CarouselProject, Conversation, Document, User
from rag_backend.domain.models.user import UserRole
from rag_backend.infrastructure.database.models import BlogPostModel, UserModel
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.business_profile import company_opens


class ContentAccessRequest(TypedDict):
    """Bundled parameters for content access assertions."""

    content_id: str
    content_type: str
    user: UserModel


@dataclass(frozen=True)
class ContentTarget:
    """Bundled content identifier for reviewer assignment."""

    content_id: str
    content_type: str


def _user_is_admin(user: UserModel) -> bool:
    return user.role == UserRole.ADMIN.value


def assert_owner_or_admin(resource_owner_id: str | None, user: UserModel) -> None:
    """Raise 403 when the user is neither admin nor resource owner."""
    if _user_is_admin(user):
        return
    if resource_owner_id is None or resource_owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ERR_ACCESS_DENIED_NOT_OWNER,
        )


def assert_domain_owner_or_admin(
    resource_owner_id: str | UUID | None,
    user: User,
) -> None:
    """Raise 403 when the domain user is neither admin nor resource owner."""
    if user.is_admin():
        return
    owner_str = str(resource_owner_id) if resource_owner_id is not None else None
    if owner_str is None or owner_str != str(user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ERR_ACCESS_DENIED_NOT_OWNER,
        )


def owns_carousel(
    carousel: CarouselProject | CarouselProjectModel, user: User | UserModel
) -> bool:
    """Whether the user made the carousel, or is an administrator."""
    if user.role == UserRole.ADMIN.value:
        return True
    return carousel.owner_id is not None and str(carousel.owner_id) == str(user.id)


def may_open_carousel(
    carousel: CarouselProject | CarouselProjectModel, user: User | UserModel
) -> bool:
    """A company's user opens the company's carousels; anyone else, their own."""
    by_company = company_opens(carousel)
    return owns_carousel(carousel, user) if by_company is None else by_company


def assert_carousel_access(
    carousel: CarouselProject | CarouselProjectModel, user: User | UserModel
) -> None:
    """Raise 403 when the user may not open the carousel."""
    if not may_open_carousel(carousel, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ERR_ACCESS_DENIED_NOT_OWNER,
        )


def raise_conversation_not_found() -> NoReturn:
    """Raise the one 404 used for unknown AND inaccessible conversations."""
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=ERR_CONVERSATION_NOT_FOUND,
    )


def _owns_or_admin(conversation: Conversation, user: User | None) -> bool:
    if user is None:
        return False
    return user.is_admin() or str(conversation.user_id) == str(user.id)


def assert_conversation_writable(
    conversation: Conversation, caller: ConversationCaller
) -> None:
    """Allow chatting only in a conversation the caller holds.

    An anonymous conversation needs the visitor's ``anon_token`` issued for
    it; a signed-in user's conversation needs its owner or an admin. Anyone
    else gets the same 404 as an unknown id, so existence is never revealed.
    """
    if conversation.user_id is None:
        if str(conversation.id) not in caller.anon_conversation_ids:
            raise_conversation_not_found()
        return
    if not _owns_or_admin(conversation, caller.user):
        raise_conversation_not_found()


def assert_conversation_access(conversation: Conversation, user: User) -> None:
    """Require the conversation owner or an admin; anything else is a 404."""
    if conversation.user_id is None or not _owns_or_admin(conversation, user):
        raise_conversation_not_found()


def assert_document_access(document: Document, user: User) -> None:
    """Ensure the authenticated user owns the document."""
    assert_domain_owner_or_admin(document.owner_id, user)


def guard_blog_post_update_fields(
    update_data: dict[str, object],
    *,
    is_admin: bool,
) -> None:
    """Reject workflow fields on PUT; strip ownership fields for non-admins."""
    if not is_admin:
        update_data.pop("author_id", None)
        update_data.pop("reviewer_id", None)
    for field in WORKFLOW_IMMUTABLE_UPDATE_FIELDS:
        if field in update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERR_WORKFLOW_FIELD_IMMUTABLE,
            )


async def get_blog_post_for_user(
    db: AsyncSession,
    post_id: UUID,
    user: UserModel,
) -> BlogPostModel:
    """Load a blog post and verify the caller may edit it."""
    post = await db.get(BlogPostModel, str(post_id))
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_BLOG_POST_NOT_FOUND.format(post_id=post_id),
        )
    assert_owner_or_admin(post.author_id, user)
    return post


async def get_blog_post_for_read(
    db: AsyncSession,
    post_id: UUID,
    user: UserModel,
) -> BlogPostModel:
    """Load a blog post and verify the caller may read it."""
    post = await db.get(BlogPostModel, str(post_id))
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_BLOG_POST_NOT_FOUND.format(post_id=post_id),
        )
    if _user_is_admin(user):
        return post
    if _user_is_assigned_reviewer(post.reviewer_id, user):
        return post
    assert_owner_or_admin(post.author_id, user)
    return post


async def get_blog_post_by_id(
    db: AsyncSession,
    post_id: UUID,
) -> BlogPostModel:
    """Load a blog post without ownership check."""
    post = await db.get(BlogPostModel, str(post_id))
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_BLOG_POST_NOT_FOUND.format(post_id=post_id),
        )
    return post


async def lock_blog_post(db: AsyncSession, post_id: UUID | str) -> BlogPostModel:
    """``SELECT ... FOR UPDATE`` a blog post, refreshing the loaded instance.

    Writes that ran a slow provider call (image, rewrite, translation) re-read
    the row here so they apply onto the LATEST document and status.
    """
    result = await db.execute(
        select(BlogPostModel)
        .where(BlogPostModel.id == str(post_id))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    post = result.scalar_one_or_none()
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_BLOG_POST_NOT_FOUND.format(post_id=post_id),
        )
    return post


def assert_blog_post_status(
    post: BlogPostModel, expected_status: BlogPostStatus
) -> None:
    """Raise when the post is not in the expected workflow status."""
    if post.status != expected_status.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERR_BLOG_INVALID_STATUS,
        )


def assert_blog_post_reviewer_or_admin(post: BlogPostModel, user: UserModel) -> None:
    """Ensure the caller is the assigned reviewer or an admin."""
    if _user_is_admin(user):
        return
    if post.reviewer_id is None or post.reviewer_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ERR_NOT_ASSIGNED_REVIEWER,
        )


async def validate_reviewer_user(db: AsyncSession, reviewer_id: str) -> UserModel:
    """Ensure the reviewer exists and can review content."""
    reviewer = await db.get(UserModel, reviewer_id)
    if reviewer is None or not reviewer.is_active:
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


def _user_is_assigned_reviewer(reviewer_id: str | None, user: UserModel) -> bool:
    return reviewer_id is not None and reviewer_id == user.id


async def _blog_post_or_404(db: AsyncSession, content_id: str) -> BlogPostModel:
    post = await db.get(BlogPostModel, content_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_BLOG_POST_NOT_FOUND.format(post_id=content_id),
        )
    return post


async def _carousel_or_404(db: AsyncSession, content_id: str) -> CarouselProjectModel:
    project = await db.get(CarouselProjectModel, content_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_CAROUSEL_NOT_FOUND,
        )
    return project


async def assert_content_owner_or_admin(
    db: AsyncSession,
    request: ContentAccessRequest,
) -> None:
    """Verify the user owns the content or is an admin (not assigned reviewers)."""
    content_id = request["content_id"]
    content_type = request["content_type"]
    user = request["user"]
    if content_type == CONTENT_TYPE_BLOG_POST:
        post = await _blog_post_or_404(db, content_id)
        assert_owner_or_admin(post.author_id, user)
        return
    if content_type == CONTENT_TYPE_CAROUSEL:
        project = await _carousel_or_404(db, content_id)
        assert_carousel_access(project, user)
        return
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=ERR_INVALID_CONTENT_TYPE,
    )


async def assert_content_access(
    db: AsyncSession,
    request: ContentAccessRequest,
) -> None:
    """Verify the user may access workflow content (blog post or carousel)."""
    content_id = request["content_id"]
    content_type = request["content_type"]
    user = request["user"]
    if content_type == CONTENT_TYPE_BLOG_POST:
        post = await _blog_post_or_404(db, content_id)
        if not _user_is_admin(user) and not _user_is_assigned_reviewer(
            post.reviewer_id, user
        ):
            assert_owner_or_admin(post.author_id, user)
    elif content_type == CONTENT_TYPE_CAROUSEL:
        project = await _carousel_or_404(db, content_id)
        if company_opens(project) is not None or not _user_is_assigned_reviewer(
            project.assigned_reviewer_id, user
        ):
            assert_carousel_access(project, user)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERR_INVALID_CONTENT_TYPE,
        )


async def assert_audit_aggregate_access(
    db: AsyncSession,
    request: ContentAccessRequest,
) -> None:
    """Verify the user may read audit logs for an aggregate.

    The caller passes aggregate_type as ``content_type`` and
    aggregate_id as ``content_id`` in the request.
    """
    aggregate_type = request["content_type"]
    aggregate_id = request["content_id"]
    if aggregate_type == AGGREGATE_TYPE_BLOG_POST:
        content_type = CONTENT_TYPE_BLOG_POST
    elif aggregate_type == AGGREGATE_TYPE_PROJECT:
        content_type = CONTENT_TYPE_CAROUSEL
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERR_INVALID_CONTENT_TYPE,
        )
    await assert_content_access(
        db,
        ContentAccessRequest(
            content_id=aggregate_id,
            content_type=content_type,
            user=request["user"],
        ),
    )


async def assign_content_reviewer(
    db: AsyncSession,
    target: ContentTarget,
    *,
    reviewer_id: str,
) -> None:
    """Persist reviewer assignment on supported content types."""
    if target.content_type != CONTENT_TYPE_BLOG_POST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERR_REVIEWER_ASSIGNMENT_UNSUPPORTED,
        )
    post = await db.get(BlogPostModel, target.content_id)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_BLOG_POST_NOT_FOUND.format(post_id=target.content_id),
        )
    post.reviewer_id = reviewer_id
    await db.flush()


__all__ = [
    "ContentAccessRequest",
    "ContentTarget",
    "assert_audit_aggregate_access",
    "assert_blog_post_reviewer_or_admin",
    "assert_blog_post_status",
    "assert_carousel_access",
    "assert_content_access",
    "assert_content_owner_or_admin",
    "assert_conversation_access",
    "assert_conversation_writable",
    "assert_document_access",
    "assert_domain_owner_or_admin",
    "assert_owner_or_admin",
    "assign_content_reviewer",
    "get_blog_post_by_id",
    "get_blog_post_for_read",
    "get_blog_post_for_user",
    "guard_blog_post_update_fields",
    "lock_blog_post",
    "may_open_carousel",
    "owns_carousel",
    "raise_conversation_not_found",
    "validate_reviewer_user",
]
