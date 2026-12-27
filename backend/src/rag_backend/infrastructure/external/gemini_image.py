"""Google Gemini image generation service."""

import asyncio
from math import gcd
from pathlib import Path

from google import genai
from google.genai import types

from rag_backend.domain.constants.retry import GEMINI_MAX_ATTEMPTS
from rag_backend.domain.protocols import ImageGenerationService
from rag_backend.domain.retry import retry_sync

_ERR_NO_IMAGE_DATA = "No image data in Gemini response"
_ERR_GEMINI_NOT_CONFIGURED = (
    "Gemini API key is not configured. Set GEMINI_API_KEY or GOOGLE_API_KEY."
)


def _shape(size: str | None) -> types.ImageConfig | None:
    """The model takes proportions, not pixels: "1024x1536" is "2:3"."""
    if size is None:
        return None
    width, height = (int(side) for side in size.split("x"))
    unit = gcd(width, height)
    return types.ImageConfig(aspect_ratio=f"{width // unit}:{height // unit}")


class GeminiImageService(ImageGenerationService):
    """Google Gemini image generation implementation."""

    def __init__(self, api_key: str) -> None:
        raw_key = (
            api_key.get_secret_value()
            if hasattr(api_key, "get_secret_value")
            else api_key
        )
        if not raw_key:
            self._client = None
        else:
            try:
                self._client = genai.Client(api_key=raw_key)
            except (ValueError, AttributeError):
                self._client = None

    def _generate_image_blocking(
        self,
        prompt: str,
        output_path: str,
        size: str | None,
    ) -> str:
        """Synchronous image generation; runs in a thread pool.

        ``generate_content`` is a blocking HTTP call. Wrapping it in
        ``asyncio.to_thread`` keeps the event loop free so the FastAPI
        server can continue serving ``/status`` polls while images are
        being generated.
        """
        if self._client is None:
            raise RuntimeError(_ERR_GEMINI_NOT_CONFIGURED)
        for attempt in retry_sync(attempts=GEMINI_MAX_ATTEMPTS):
            with attempt:
                response = self._client.models.generate_content(
                    model="gemini-3.1-flash-image-preview",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=["IMAGE", "TEXT"],
                        image_config=_shape(size),
                    ),
                )

        for part in response.candidates[0].content.parts:
            if part.inline_data:
                output_dir = Path(output_path).parent
                output_dir.mkdir(parents=True, exist_ok=True)
                with Path(output_path).open("wb") as f:
                    f.write(part.inline_data.data)
                return output_path

        raise RuntimeError(_ERR_NO_IMAGE_DATA)

    async def generate_image(
        self,
        prompt: str,
        output_path: str,
        size: str | None = None,
    ) -> str:
        """Generate an image from a text prompt and save to output_path.

        Returns the path to the saved image file.
        """
        return await asyncio.to_thread(
            self._generate_image_blocking, prompt, output_path, size
        )
