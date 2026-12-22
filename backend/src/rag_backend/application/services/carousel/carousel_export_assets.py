"""Prepare on-disk carousel assets before Playwright slide export."""

from __future__ import annotations

from pathlib import Path

from rag_backend.domain.constants import SHARED_IMAGES_DIR_NAME
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import carousel_profile

_OPTIMIZED_IMAGE_MAX_EDGE_PX = 1600
_OPTIMIZED_IMAGE_JPEG_QUALITY = 82
_AVATAR_SOURCE_DIRS: tuple[Path, ...] = (
    Path("/app/assets"),
    Path("/app/frontend/public"),
    Path(__file__).resolve().parents[6] / "frontend/public",
)


def optimize_carousel_artwork_images(images_dir: Path) -> None:
    """Shrink hero images so Playwright preflight can decode slides in time."""
    if not images_dir.is_dir():
        return
    from PIL import Image

    for image_file in sorted(images_dir.glob("slide_*.jpg")):
        with Image.open(image_file) as img:
            converted = img.convert("RGB")
            converted.thumbnail((
                _OPTIMIZED_IMAGE_MAX_EDGE_PX,
                _OPTIMIZED_IMAGE_MAX_EDGE_PX,
            ))
            converted.save(
                image_file,
                "JPEG",
                quality=_OPTIMIZED_IMAGE_JPEG_QUALITY,
                optimize=True,
            )


def avatar_source(asset: str) -> Path | None:
    """The shipped file of a profile's avatar, or None when there is none."""
    candidates = (directory / asset for directory in _AVATAR_SOURCE_DIRS)
    return next((path for path in candidates if path.is_file()), None)


def ensure_cta_avatar_image(output_dir: Path, asset: str | None) -> None:
    """Copy the profile's avatar next to the slides that show it."""
    images_dir = output_dir / SHARED_IMAGES_DIR_NAME
    images_dir.mkdir(parents=True, exist_ok=True)
    if asset is None or (images_dir / asset).is_file():
        return
    source = avatar_source(asset)
    if source is not None:
        (images_dir / asset).write_bytes(source.read_bytes())


def prepare_carousel_export_assets(output_dir: Path, project: CarouselProject) -> None:
    """Ensure export prerequisites exist before Playwright screenshot capture."""
    images_dir = output_dir / SHARED_IMAGES_DIR_NAME
    ensure_cta_avatar_image(output_dir, carousel_profile(project).identity.avatar_asset)
    optimize_carousel_artwork_images(images_dir)


__all__ = [
    "avatar_source",
    "ensure_cta_avatar_image",
    "optimize_carousel_artwork_images",
    "prepare_carousel_export_assets",
]
