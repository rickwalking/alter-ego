"""Who a carousel's slides speak for, from the profile stored on the carousel.

A project's own creator name, handle and avatar win over the profile's. A value
neither declares stays ``None`` and is not drawn; nothing falls back to another
profile.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.cta_copy import cta_copy
from rag_backend.domain.closing_line import CLOSING_LINE_KEY, own_closing_line
from rag_backend.domain.constants import SHARED_IMAGES_DIR_NAME
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import LocalizedCta, carousel_profile


@dataclass(frozen=True)
class SlideIdentity:
    """The author shown on the slides."""

    name: str
    handle: str
    website: str | None
    avatar_src: str | None
    cta: LocalizedCta

    def cta_sentence(self, goal: str | None, language: str) -> str:
        """The last slide's sentence for ``goal``."""
        return cta_copy(self.cta, goal, language).format(
            handle=handle_with_at(self.handle)
        )


def handle_with_at(handle: str) -> str:
    """``name.ai`` → ``@name.ai``; an ``@`` already there is kept."""
    return handle if handle.startswith("@") else f"@{handle}"


def slide_identity(project: CarouselProject) -> SlideIdentity:
    """The identity of ``project``, from its stored profile and its own fields."""
    profile = carousel_profile(project)
    declared = profile.identity
    return SlideIdentity(
        name=project.creator_name or declared.creator_name,
        handle=project.creator_handle or declared.handle,
        website=declared.website,
        avatar_src=project_avatar_src(project) or _asset_src(declared.avatar_asset),
        cta=profile.editorial.cta,
    )


def closing_line(
    slide: Mapping[str, object], project: CarouselProject, language: str
) -> str:
    """What the last slide says: the line written for it, or the studio's sentence."""
    own = own_closing_line(slide.get(CLOSING_LINE_KEY))
    return own or slide_identity(project).cta_sentence(project.cta_goal, language)


def project_avatar_src(project: CarouselProject) -> str | None:
    """The project's own avatar; a staged managed asset wins over a legacy URL."""
    if project.creator_asset_id is not None and project.creator_asset_staged_path:
        return project.creator_asset_staged_path
    return project.creator_avatar_url or None


def _asset_src(asset: str | None) -> str | None:
    return f"{SHARED_IMAGES_DIR_NAME}/{asset}" if asset else None


__all__ = [
    "SlideIdentity",
    "closing_line",
    "handle_with_at",
    "project_avatar_src",
    "slide_identity",
]
