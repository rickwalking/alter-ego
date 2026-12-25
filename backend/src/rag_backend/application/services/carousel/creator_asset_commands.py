"""The inputs of ``CreatorAssetService``."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from rag_backend.domain.models import CarouselProject, User
from rag_backend.domain.models.carousel_creator_asset import CarouselCreatorAsset


@dataclass(frozen=True)
class StageCreatorAssetCommand:
    asset: CarouselCreatorAsset
    staging_root: Path


@dataclass(frozen=True)
class CreatorAssetUploadCommand:
    project: CarouselProject
    user: User
    content: bytes
    declared_mime: str


@dataclass(frozen=True)
class CreatorAssetSelectCommand:
    project: CarouselProject
    user: User
    creator_asset_id: UUID


@dataclass(frozen=True)
class LibraryUploadCommand:
    """A photo for the owner's library (no project binding)."""

    user: User
    content: bytes
    declared_mime: str
    role: str | None = None
    pose_tag: str | None = None


@dataclass(frozen=True)
class HookPhotoCommand:
    """Bind a library photo as the project's slide-1 photo."""

    project: CarouselProject
    user: User
    creator_asset_id: UUID
    output_root: Path


__all__ = [
    "CreatorAssetSelectCommand",
    "CreatorAssetUploadCommand",
    "HookPhotoCommand",
    "LibraryUploadCommand",
    "StageCreatorAssetCommand",
]
