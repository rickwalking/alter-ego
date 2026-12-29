"""PostgreSQL repository for carousel projects."""

from uuid import UUID

from sqlalchemy import ColumnElement, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.constants.blog_post import BlogPostOrigin, BlogPostStatus
from rag_backend.domain.constants.distribution import (
    DISTRIBUTION_CAPTION_KEY,
    DISTRIBUTION_LINKEDIN_POST_EN_KEY,
    DISTRIBUTION_LINKEDIN_POST_PT_KEY,
)
from rag_backend.domain.models import (
    CarouselImageGeneration,
    CarouselProject,
    CarouselSlide,
    CarouselStatus,
    ResearchSource,
)
from rag_backend.domain.protocols import CarouselRepository
from rag_backend.domain.protocols.repositories import _ProjectQuery
from rag_backend.infrastructure.database.carousel_author import stamp_author
from rag_backend.infrastructure.database.distribution_home import (
    read_distribution,
    write_distribution,
)
from rag_backend.infrastructure.database.models import (
    CarouselImageGenerationModel,
    CarouselProjectModel,
    CarouselSlideModel,
    ResearchSourceModel,
)
from rag_backend.infrastructure.database.models.blog_post import BlogPostModel
from rag_backend.infrastructure.database.models.carousel_creator_asset import (
    CarouselCreatorAssetModel,
)
from rag_backend.modules.business_profile import chosen_carousels, publishable_carousels

_ERR_PROJECT_NOT_FOUND = "Carousel project {} not found"
_ERR_SLIDE_NOT_FOUND = "Carousel slide {} not found"


async def _detach_carousel_blog_posts(
    session: AsyncSession,
    project_id: str,
) -> None:
    """Flip the project's carousel-origin blog rows out of ``published``.

    Called right before the project row is deleted. The FK is ``ON DELETE SET
    NULL``, so without this flip a published carousel-origin post would survive
    its parent's deletion as an orphan that is still publicly visible yet
    unmanageable. Reverting it to ``draft`` (clearing publish stamps, bumping
    ``lock_version``) makes the detached row invisible publicly and
    hard-deletable like a standalone one. Flushed, not committed — shares the
    caller's delete transaction.
    """
    await session.execute(
        update(BlogPostModel)
        .where(
            BlogPostModel.project_id == project_id,
            BlogPostModel.origin == BlogPostOrigin.CAROUSEL.value,
            BlogPostModel.status == BlogPostStatus.PUBLISHED.value,
        )
        .values(
            status=BlogPostStatus.DRAFT.value,
            published_at=None,
            submitted_for_review_at=None,
            lock_version=BlogPostModel.lock_version + 1,
        )
    )
    await session.flush()


class PostgresCarouselRepository(CarouselRepository):
    """PostgreSQL implementation of CarouselRepository protocol."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_project(self, project: CarouselProject) -> CarouselProject:
        """Create a new carousel project, signed as its persona."""
        await stamp_author(self._session, project)
        model = CarouselProjectModel.from_entity(project)
        self._session.add(model)
        await self._session.flush()
        await write_distribution(self._session, project)
        await self._session.commit()
        await self._session.refresh(model)
        return model.to_entity()

    async def get_project_by_id(self, project_id: UUID) -> CarouselProject | None:
        """Get a carousel project by its ID with slides and sources.

        The POV slide-1 photo (``hook_asset_id``) is staged at the same relative path.
        """
        stmt = select(CarouselProjectModel).where(
            CarouselProjectModel.id == str(project_id)
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return None
        entity = model.to_entity()
        if model.creator_asset_id:
            asset_model = await self._session.get(
                CarouselCreatorAssetModel,
                str(model.creator_asset_id),
            )
            if asset_model is not None:
                entity.creator_asset_staged_path = asset_model.relative_path
        if model.hook_asset_id:
            hook_model = await self._session.get(
                CarouselCreatorAssetModel, str(model.hook_asset_id)
            )
            if hook_model is not None:
                entity.hook_asset_staged_path = hook_model.relative_path
        await self._overlay_distribution(entity)
        return entity

    async def read_distribution(self, project_id: str) -> dict[str, str | None] | None:
        """Read the canonical distribution payload for a project.

        The single read seam over ``blog_posts.distribution``; exposed on the
        repository so outer layers (e.g. the phase-5 migration via the admin edge)
        can source caption/LinkedIn from the canonical home without importing the
        infrastructure accessor directly.
        """
        return await read_distribution(self._session, project_id)

    async def _overlay_distribution(self, entity: CarouselProject) -> None:
        """Source the distribution copy from the canonical home.

        Overlays ``caption`` / ``linkedin_post_pt`` / ``linkedin_post_en`` on a
        freshly-loaded carousel entity from the canonical
        ``blog_posts.distribution`` home so every reader that consumes a project
        loaded through this repository sources those three fields from the
        canonical home. When no carousel-origin row exists yet (no canonical
        home), the entity keeps its ORM-mapped values. A field the home has never
        received (``None``, e.g. a blog draft created with an empty
        ``distribution``) also keeps the saved column value: overlaying ``None``
        made the next save of the entity (the public release on approval) wipe a
        saved caption.
        """
        distribution = await read_distribution(self._session, str(entity.id))
        if distribution is None:
            return
        entity.caption = _canonical_or_saved(
            distribution[DISTRIBUTION_CAPTION_KEY], entity.caption
        )
        entity.linkedin_post_pt = _canonical_or_saved(
            distribution[DISTRIBUTION_LINKEDIN_POST_PT_KEY], entity.linkedin_post_pt
        )
        entity.linkedin_post_en = _canonical_or_saved(
            distribution[DISTRIBUTION_LINKEDIN_POST_EN_KEY], entity.linkedin_post_en
        )

    async def get_all_projects(
        self,
        *,
        query: _ProjectQuery,
    ) -> list[CarouselProject]:
        """Get all carousel projects with optional filtering."""
        order_column = (
            CarouselProjectModel.created_at
            if query.get("order_by_created")
            else CarouselProjectModel.updated_at
        )
        stmt = select(CarouselProjectModel).order_by(order_column.desc())
        status = query.get("status")
        if status is not None:
            stmt = stmt.where(CarouselProjectModel.status == status.value)
        if query.get("public_only"):
            stmt = stmt.where(*_public_rows())
        else:
            stmt = stmt.where(chosen_carousels())
        owner_id = query.get("owner_id")
        if owner_id is not None:
            stmt = stmt.where(CarouselProjectModel.owner_id == owner_id)
        stmt = stmt.limit(query.get("limit", 100)).offset(query.get("offset", 0))
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [model.to_entity() for model in models]

    async def update_project(self, project: CarouselProject) -> CarouselProject:
        """Update an existing carousel project."""
        stmt = select(CarouselProjectModel).where(
            CarouselProjectModel.id == str(project.id)
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise ValueError(_ERR_PROJECT_NOT_FOUND.format(project.id))
        model.update_from_entity(project)
        await self._session.flush()
        await write_distribution(self._session, project)
        await self._session.commit()
        await self._session.refresh(model)
        return model.to_entity()

    async def delete_project(self, project_id: UUID) -> bool:
        """Delete a carousel project and its slides.

        Any published carousel-origin blog row is flipped back to draft in the
        same transaction so the FK's ``ON DELETE SET NULL`` cannot
        leave an orphaned row that is still publicly visible.
        """
        stmt = select(CarouselProjectModel).where(
            CarouselProjectModel.id == str(project_id)
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return False
        await _detach_carousel_blog_posts(self._session, str(project_id))
        await self._session.delete(model)
        await self._session.flush()
        await self._session.commit()
        return True

    async def create_slide(self, slide: CarouselSlide) -> CarouselSlide:
        """Create a new carousel slide."""
        model = CarouselSlideModel.from_entity(slide)
        self._session.add(model)
        await self._session.flush()
        await self._session.commit()
        await self._session.refresh(model)
        return model.to_entity()

    async def get_slides_by_project(self, project_id: UUID) -> list[CarouselSlide]:
        """Get all slides for a project ordered by slide_number."""
        stmt = (
            select(CarouselSlideModel)
            .where(CarouselSlideModel.project_id == str(project_id))
            .order_by(CarouselSlideModel.slide_number)
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [model.to_entity() for model in models]

    async def update_slide(self, slide: CarouselSlide) -> CarouselSlide:
        """Update an existing carousel slide."""
        stmt = select(CarouselSlideModel).where(CarouselSlideModel.id == str(slide.id))
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise ValueError(_ERR_SLIDE_NOT_FOUND.format(slide.id))
        model.update_from_entity(slide)
        await self._session.flush()
        await self._session.commit()
        await self._session.refresh(model)
        return model.to_entity()

    async def get_image_generation_by_key(
        self,
        generation_key: str,
    ) -> CarouselImageGeneration | None:
        """Get an image generation attempt by deterministic key."""
        stmt = select(CarouselImageGenerationModel).where(
            CarouselImageGenerationModel.generation_key == generation_key
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return model.to_entity() if model is not None else None

    async def upsert_image_generation(
        self,
        generation: CarouselImageGeneration,
    ) -> CarouselImageGeneration:
        """Create or update an image generation attempt by generation key."""
        stmt = select(CarouselImageGenerationModel).where(
            CarouselImageGenerationModel.generation_key == generation.generation_key
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            model = CarouselImageGenerationModel.from_entity(generation)
            self._session.add(model)
        else:
            model.update_from_entity(generation)
        await self._session.flush()
        await self._session.commit()
        await self._session.refresh(model)
        return model.to_entity()

    async def delete_slides_by_project(self, project_id: UUID) -> bool:
        """Delete all slides for a project."""
        stmt = select(CarouselSlideModel).where(
            CarouselSlideModel.project_id == str(project_id)
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        if not models:
            return False
        for model in models:
            await self._session.delete(model)
        await self._session.flush()
        await self._session.commit()
        return True

    async def create_research_source(self, source: ResearchSource) -> ResearchSource:
        """Create a new research source."""
        model = ResearchSourceModel.from_entity(source)
        self._session.add(model)
        await self._session.flush()
        await self._session.commit()
        await self._session.refresh(model)
        return model.to_entity()

    async def get_sources_by_project(self, project_id: UUID) -> list[ResearchSource]:
        """Get all research sources for a project."""
        stmt = (
            select(ResearchSourceModel)
            .where(ResearchSourceModel.project_id == str(project_id))
            .order_by(ResearchSourceModel.created_at)
        )
        result = await self._session.execute(stmt)
        models = result.scalars().all()
        return [model.to_entity() for model in models]

    async def count(
        self,
        status: CarouselStatus | None = None,
        *,
        public_only: bool = False,
        owner_id: str | None = None,
    ) -> int:
        """Count carousel projects with optional filters."""
        stmt = select(func.count(CarouselProjectModel.id))
        if status is not None:
            stmt = stmt.where(CarouselProjectModel.status == status.value)
        if public_only:
            stmt = stmt.where(*_public_rows())
        else:
            stmt = stmt.where(chosen_carousels())
        if owner_id is not None:
            stmt = stmt.where(CarouselProjectModel.owner_id == owner_id)
        result = await self._session.execute(stmt)
        return result.scalar_one()


def _public_rows() -> tuple[ColumnElement[bool], ColumnElement[bool]]:
    """Released carousels whose profile may publish."""
    return CarouselProjectModel.is_public.is_(True), publishable_carousels()


def _canonical_or_saved(canonical: str | None, saved: str | None) -> str | None:
    """The canonical home's text, or the saved column when the home has none."""
    return saved if canonical is None else canonical
