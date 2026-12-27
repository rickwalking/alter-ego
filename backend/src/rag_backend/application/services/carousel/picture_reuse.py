"""Whether a slide keeps the picture it has, or gets drawn."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rag_backend.application.services.carousel.image_generation_records import (
    GENERATION_STATUS_RECOVERED,
    GENERATION_STATUS_REUSED,
    GENERATION_STATUS_SUCCEEDED,
    is_own_picture,
    reuse_recorded_generation,
)
from rag_backend.application.services.carousel.image_prompt_package import (
    METADATA_GENERATION_KEY,
    ImagePromptPackage,
)
from rag_backend.domain.models import CarouselSlide
from rag_backend.domain.picture_round import PictureRound
from rag_backend.domain.protocols import CarouselRepository

_PNG_MAGIC = b"\x89PNG"
_ERR_INVALID_IMAGE = "Generated image is not a valid JPEG: {}"


@dataclass(frozen=True)
class PictureLookup:
    """One slide that needs a picture, and the round it is in, if any."""

    prompt: ImagePromptPackage
    image_path: str
    slide: CarouselSlide | None
    round: PictureRound | None = None


def ensure_jpeg_format(image_path: str) -> str:
    """Convert PNG image data to JPEG if the file was saved with a .jpg extension.

    Some providers (e.g. OpenAI DALL-E) return PNG bytes but the pipeline
    hardcodes a .jpg path. Re-encode to JPEG so content-type and extension agree.
    """
    path = Path(image_path)
    if not path.exists():
        return image_path
    with path.open("rb") as f:
        header = f.read(4)
    try:
        from PIL import Image as PILImage

        if header == _PNG_MAGIC:
            with PILImage.open(path) as img:
                if img.mode in {"RGBA", "P"}:
                    img = img.convert("RGB")
                img.save(path, "JPEG", quality=95)
        with PILImage.open(path) as img:
            image_format = img.format
            img.verify()
    except Exception as exc:
        raise RuntimeError(_ERR_INVALID_IMAGE.format(path)) from exc
    if image_format != "JPEG":
        raise RuntimeError(_ERR_INVALID_IMAGE.format(path))
    return image_path


def _candidate_image_paths(slide: CarouselSlide, image_path: str) -> tuple[Path, ...]:
    own = Path(image_path)
    stored = Path(slide.image_path) if (slide.image_path or "").strip() else own
    return (stored, own) if is_own_picture(stored, own.parent) else (own,)


def _picture_on_disk(slide: CarouselSlide, image_path: str) -> str | None:
    for candidate in _candidate_image_paths(slide, image_path):
        if not candidate.is_file():
            continue
        try:
            return ensure_jpeg_format(str(candidate))
        except RuntimeError:
            continue
    return None


def _made_for_the_prompt(slide: CarouselSlide, prompt: ImagePromptPackage) -> bool:
    key = slide.metadata.get(METADATA_GENERATION_KEY)
    return not isinstance(key, str) or key == prompt.generation_key


async def picture_to_reuse(
    repo: CarouselRepository, lookup: PictureLookup
) -> tuple[str | None, str]:
    """The picture the slide keeps, None when it is drawn; and what that is called.

    In a round the list decides: a listed slide is drawn once and every other one keeps
    its picture, whatever the prompt says now. Without a round the prompt decides.
    """
    slide, picked = lookup.slide, lookup.round
    if slide is not None and picked is not None:
        if picked.still_draws(slide.slide_number, slide.metadata):
            return None, GENERATION_STATUS_SUCCEEDED
        if kept := _picture_on_disk(slide, lookup.image_path):
            return kept, GENERATION_STATUS_RECOVERED
    folder = Path(lookup.image_path).parent
    if recorded := await reuse_recorded_generation(repo, lookup.prompt, folder):
        return recorded, GENERATION_STATUS_REUSED
    if slide is None or not _made_for_the_prompt(slide, lookup.prompt):
        return None, GENERATION_STATUS_SUCCEEDED
    found = _picture_on_disk(slide, lookup.image_path)
    return found, GENERATION_STATUS_RECOVERED if found else GENERATION_STATUS_SUCCEEDED


__all__ = ["PictureLookup", "ensure_jpeg_format", "picture_to_reuse"]
