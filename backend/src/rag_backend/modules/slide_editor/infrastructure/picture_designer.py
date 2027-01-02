"""The one who draws the picture of a slide: reads the wish, then draws or changes.

The text model and the image model are asked with versioned prompts; what the person and
the slide say goes in as delimited data.
"""

from __future__ import annotations

import asyncio
import json
import tempfile
from collections.abc import Mapping
from contextlib import AbstractContextManager
from dataclasses import dataclass, replace
from pathlib import Path

from langchain_core.language_models import BaseChatModel

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.llm_json_retry import JsonRetryPolicy, ainvoke_json
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.application.services.carousel.image_prompt_package import (
    ImagePromptPackageRequest,
    render_image_prompt_package,
)
from rag_backend.application.services.carousel.image_rate_limit import (
    RetryOptions,
    generate_with_retry_after,
)
from rag_backend.application.services.carousel.picture_reuse import ensure_jpeg_format
from rag_backend.application.services.carousel.picture_wishes import direction_of
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.application.services.image_prompt_sanitizer import (
    sanitize_image_prompt,
)
from rag_backend.domain.agent_words import whole_words
from rag_backend.domain.constants import IMAGE_MODEL_OPENAI, SHARED_IMAGES_DIR_NAME
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.constants.image_style_prompts import STYLE_NAMES
from rag_backend.domain.constants.langfuse_tracing import (
    TRACE_CONTENT_TYPE_CAROUSEL,
    TRACE_FIELD_AGENT_NAME,
    TRACE_FIELD_CONTENT_TYPE,
    TRACE_FIELD_PHASE,
    TRACE_FIELD_PROJECT_ID,
    TRACE_FIELD_USER_ID,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.picture_edit import PictureEdit
from rag_backend.domain.protocols import EditingImageService
from rag_backend.infrastructure.llm.json_utils import extract_json
from rag_backend.modules.slide_editor.application.pictures import (
    NewPicture,
    keep_picture,
)
from rag_backend.modules.slide_editor.constants import PictureMode
from rag_backend.modules.slide_editor.domain.picture_request import (
    PictureRequest,
    SlideWish,
    WishReading,
)

_DOMAIN, _READ, _EDIT, _VERSION = "picture_wish", "slide", "edit", "v3"
_AGENT = "slide_designer"
_TRACE_PHASE = "slide_picture"
_NO_TEXT = "-"
_ASK = "ask"
_MAX_SCENE_CHARS = 1500
_WIDE_SIZE = "1536x1024"
_ATTEMPTS = 5
_JPEG = ".jpg"


def _data(text: str, tag: str) -> str:
    return delimited(sanitize_llm_input(text) or _NO_TEXT, tag)


def wish_prompt(wish: SlideWish) -> str:
    """What the text model is asked about one wish."""
    prompt, _settings = render_prompt(
        _DOMAIN,
        _READ,
        {
            "texts": _data("\n".join(wish.texts), "texts"),
            "shows": _data(wish.shows, "shows"),
            "direction": _data(wish.direction, "direction"),
            "wish": _data(wish.wish, "wish"),
            "style": STYLE_NAMES.get(wish.style, wish.style),
        },
        version=_VERSION,
    )
    return prompt


def _text(raw: object) -> str:
    text = " ".join(raw.split()) if isinstance(raw, str) else ""
    return sanitize_llm_input(text)


def parse_reading(raw: str) -> WishReading:
    """The answer of the text model; ``ValueError`` asks it again."""
    try:
        data = extract_json(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(ERR_INVALID_JSON) from exc
    if not isinstance(data, Mapping):
        raise TypeError(ERR_INVALID_JSON)
    mode, scene = data.get("mode"), _text(data.get("scene"))[:_MAX_SCENE_CHARS]
    said = whole_words(_text(data.get("said")))
    if mode == _ASK and said:
        return WishReading(None, said=said)
    if mode not in set(PictureMode) or not scene:
        raise ValueError(ERR_INVALID_JSON)
    return WishReading(PictureMode(str(mode)), scene, said)


@dataclass(frozen=True)
class ModelDesigner:
    """``SlideDesigner`` for one request.

    ``note`` is how the studio asked for the design, and ``shown_style`` the style the
    slide's picture has now.
    """

    model: BaseChatModel
    images: EditingImageService
    project: CarouselProject
    user_id: str
    shown_style: str
    note: str = ""

    async def read(self, wish: SlideWish) -> WishReading:
        """What to draw, or a question when nobody could tell."""
        policy = JsonRetryPolicy(parse=parse_reading, agent=_AGENT, model_id=_AGENT)
        with self._trace():
            reading, _raw = await ainvoke_json(self.model, wish_prompt(wish), policy)
        return reading

    async def draw(self, request: PictureRequest) -> str:
        """Draw or change it, and keep the picture for the slides of the carousel."""
        folder = Path(self.project.output_dir or "")
        with tempfile.TemporaryDirectory(dir=folder) as drawing:
            place = Path(drawing) / f"picture{_JPEG}"
            if request.mode is PictureMode.EDIT and request.source:
                source = folder / SHARED_IMAGES_DIR_NAME / request.source
                await self._change(request, source, place)
            else:
                await self._draw_new(request, place)
            await asyncio.to_thread(ensure_jpeg_format, str(place))
            content = await asyncio.to_thread(place.read_bytes)
        return await asyncio.to_thread(
            keep_picture, self.project, NewPicture(content, _JPEG)
        )

    async def _draw_new(self, request: PictureRequest, place: Path) -> None:
        prompt, size = self._styled(request, request.scene)

        async def _generate() -> None:
            await self.images.generate_image(prompt, str(place), size)

        await generate_with_retry_after(_generate, RetryOptions(max_attempts=_ATTEMPTS))

    async def _change(self, request: PictureRequest, source: Path, place: Path) -> None:
        restyled = request.style != self.shown_style
        change, _settings = render_prompt(
            _DOMAIN,
            _EDIT,
            {"change": request.scene, "restyled": restyled},
            version=_VERSION,
        )
        styled, size = self._styled(request, change)
        edit = PictureEdit(
            job_id=request.id,
            project_id=request.project_id,
            prompt=styled if restyled else sanitize_image_prompt(change),
            source=source,
            size=size,
        )
        content = await self.images.edit_picture(edit)
        await asyncio.to_thread(place.write_bytes, content)

    def _styled(self, request: PictureRequest, scene: str) -> tuple[str, str]:
        """``scene`` in the chosen style, and the shape the carousel's pictures have.

        Only what is asked of every picture goes along: an earlier wish for this slide
        is already part of the scene when it still counts.
        """
        everywhere = " ".join(direction_of(self.project.custom_visual_details))
        project = replace(
            self.project,
            image_model=IMAGE_MODEL_OPENAI,
            image_style=request.style,
            custom_visual_details=everywhere or None,
        )
        slide = SlideData(request.slide_index, "", "", "", image_prompt=scene)
        package = render_image_prompt_package(
            ImagePromptPackageRequest(project=project, slide=slide, note=self.note)
        )
        return package.rendered_prompt, package.size or _WIDE_SIZE

    def _trace(self) -> AbstractContextManager[object]:
        from rag_backend.infrastructure.monitoring_langfuse import (
            propagate_attributes,
        )

        return propagate_attributes(
            metadata={
                TRACE_FIELD_PROJECT_ID: str(self.project.id),
                TRACE_FIELD_PHASE: _TRACE_PHASE,
                TRACE_FIELD_AGENT_NAME: _AGENT,
                TRACE_FIELD_USER_ID: self.user_id,
                TRACE_FIELD_CONTENT_TYPE: TRACE_CONTENT_TYPE_CAROUSEL,
            }
        )


__all__ = ["ModelDesigner", "parse_reading", "wish_prompt"]
