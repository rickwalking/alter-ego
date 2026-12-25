"""Which company an image belongs to.

``carousel_creator_assets.business_profile_key`` names it. An image without a key
belongs to the deployment's own profile, the personal one on the owner's server: every
image stored before the column existed is one.
"""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import ColumnElement, or_

from rag_backend.modules.business_profile import bootstrap
from rag_backend.modules.business_profile.application.carousel_profile import (
    ProfiledCarousel,
)
from rag_backend.modules.business_profile.application.chosen_company import (
    chosen_company_key,
)
from rag_backend.modules.business_profile.tenants import carousel_company_key


class CompanyAsset(Protocol):
    """An image and the company stored on it, if any."""

    @property
    def business_profile_key(self) -> str | None: ...


def own_company_key() -> str:
    """The key of the deployment's own profile."""
    return bootstrap.current_resolver().choice.key


def working_company_key() -> str:
    """The company the request works as; its own profile without a choice."""
    return chosen_company_key() or own_company_key()


def asset_company_key(asset: CompanyAsset) -> str:
    """The key of the company the image belongs to."""
    return asset.business_profile_key or own_company_key()


def is_own_asset(asset: CompanyAsset) -> bool:
    """Whether the image belongs to the deployment's own profile."""
    return asset_company_key(asset) == own_company_key()


def asset_fits_carousel(asset: CompanyAsset, carousel: ProfiledCarousel) -> bool:
    """Whether the image and the carousel belong to the same company."""
    return asset_company_key(asset) == carousel_company_key(carousel)


def same_company(asset: CompanyAsset, company: str | None) -> bool:
    """Whether the image belongs to ``company`` (None: the deployment's own)."""
    return asset_company_key(asset) == (company or own_company_key())


def assets_of(key: str) -> ColumnElement[bool]:
    """The SQL condition for the images of the company ``key`` (never NULL)."""
    from rag_backend.infrastructure.database.models.carousel_creator_asset import (
        CarouselCreatorAssetModel,
    )

    stored = CarouselCreatorAssetModel.business_profile_key
    if key != own_company_key():
        return stored == key
    return or_(stored.is_(None), stored == key)


__all__ = [
    "asset_company_key",
    "asset_fits_carousel",
    "assets_of",
    "is_own_asset",
    "own_company_key",
    "same_company",
    "working_company_key",
]
