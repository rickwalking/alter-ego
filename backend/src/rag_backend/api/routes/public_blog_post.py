"""Public, unauthenticated blog-post read API (ADR-0013).

Serves ONLY ``published`` posts through the lean allow-list schema. This
router is **role-blind by construction**: no auth dependency of any kind is
resolved (a dependency-tree test enforces it), every non-published state is a
uniform 404 (no existence leak), reads perform zero DB writes, and responses
are ``Cache-Control: no-store`` until a CDN strategy lands (ADR-0013).
Resolution is **id-only** in v1 (slug deferred — id/slug oracle risk).
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.database import get_db
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.schemas.public_blog_post import (
    PublicBlogListParams,
    PublicBlogPostListResponse,
    PublicBlogPostResponse,
    to_public_detail,
    to_public_summary,
)
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_PUBLIC_BLOG_READ
from rag_backend.domain.models.blog_document import InvalidBlogDocumentError
from rag_backend.modules.business_profile import post_may_publish
from rag_backend.modules.publishing import (
    BlogPostModel,
    public_blog_visibility_clause,
)

ERR_PUBLIC_BLOG_POST_NOT_FOUND = "blog_post_not_found"
CACHE_CONTROL_HEADER = "Cache-Control"
CACHE_CONTROL_NO_STORE = "no-store"


def _no_store(response: Response) -> None:
    """Pin ``Cache-Control: no-store`` on every public blog response."""
    response.headers[CACHE_CONTROL_HEADER] = CACHE_CONTROL_NO_STORE


router = APIRouter(tags=["public_blog_posts"], dependencies=[Depends(_no_store)])


@router.get(
    "/public/blog-posts",
    response_model=PublicBlogPostListResponse,
    summary="List published blog posts (public)",
)
@limiter.limit(RATE_LIMIT_PUBLIC_BLOG_READ)
async def list_public_blog_posts(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    params: Annotated[PublicBlogListParams, Depends()],
) -> PublicBlogPostListResponse:
    """Published-only listing; any client status filter is ignored.

    carousel-origin rows are also gated on the parent carousel being
    public (the dual-write stamps them ``published`` before the site release).
    """
    published = public_blog_visibility_clause()
    if params.project_id is not None:
        published = and_(published, BlogPostModel.project_id == str(params.project_id))
    total = (
        await db.execute(
            select(func.count()).select_from(BlogPostModel).where(published)
        )
    ).scalar_one()
    rows = (
        (
            await db.execute(
                select(BlogPostModel)
                .where(published)
                .order_by(BlogPostModel.published_at.desc())
                .limit(params.limit)
                .offset(params.offset)
            )
        )
        .scalars()
        .all()
    )
    return PublicBlogPostListResponse(
        items=[to_public_summary(row) for row in rows],
        total=total,
        limit=params.limit,
        offset=params.offset,
    )


@router.get(
    "/public/blog-posts/{post_id}",
    response_model=PublicBlogPostResponse,
    summary="Get a published blog post (public)",
)
@limiter.limit(RATE_LIMIT_PUBLIC_BLOG_READ)
async def get_public_blog_post(
    request: Request,
    post_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PublicBlogPostResponse:
    """Uniform 404 for missing AND non-published posts (no existence leak).

    A published row with a non-v2 document is not renderable: it gets the uniform 404,
    never a 500 and never a legacy adaptation. So does a post whose carousel has a
    stored profile that cannot be read.
    """
    row = (
        await db.execute(
            select(BlogPostModel)
            .where(BlogPostModel.id == str(post_id))
            .where(public_blog_visibility_clause())
        )
    ).scalar_one_or_none()
    if row is None or not await post_may_publish(db, row):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_PUBLIC_BLOG_POST_NOT_FOUND,
        )
    try:
        return to_public_detail(row)
    except InvalidBlogDocumentError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_PUBLIC_BLOG_POST_NOT_FOUND,
        ) from exc
