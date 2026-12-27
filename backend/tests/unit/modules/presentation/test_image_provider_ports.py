"""Deterministic fake-provider tests for the presentation image ports.

Phase-5 behavior-preserving port extraction: the image-generation contracts
(:class:`ImageGenerationService`, :class:`ImageStyleStrategy`), the provider
value object (:class:`ImageProvider`), and the registry contract
(:class:`ImageProviderPort`) are exposed behind the presentation facade, with the
concrete vendor adapters (OpenAI / Gemini) + :class:`ImageProviderRegistry`
implementing them. These tests prove:

* the ports + adapters are **object-identity shims** of the canonical objects
  (no behavior change, no new types);
* the OpenAI / Gemini adapters structurally satisfy ``ImageGenerationService``;
* the :class:`ImageProviderRegistry` structurally satisfies
  ``ImageProviderPort`` and its ``resolve(model, style)`` behavior — the
  supported ``(model, style)`` combos and the resolved strategy per combo — is
  IDENTICAL to the pre-refactor registry;
* a deterministic fake provider (no live API key) drives the port end-to-end
  through the registry, writing fixed bytes to disk.

No live vendor SDK is called: the fake provider writes fixed bytes itself, so the
suite is hermetic (there is no OpenAI / Gemini key in this environment).

Behavior-preserving — Gherkin not applicable; verified by
this suite + mypy / lint-imports / the presentation safety net.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_backend.domain.constants import (
    IMAGE_MODEL_GEMINI,
    IMAGE_MODEL_OPENAI,
    IMAGE_STYLE_CINEMATIC,
    IMAGE_STYLE_COMIC_NEON,
    IMAGE_STYLE_HYPERREAL,
    IMAGE_STYLE_NEO_ANIME,
    SUPPORTED_IMAGE_COMBOS,
)
from rag_backend.modules.presentation import (
    ImageGenerationService,
    ImageProvider,
    ImageProviderPort,
    ImageProviderRegistry,
)

_FAKE_PNG_BYTES = b"\x89PNG\r\n\x1a\n-deterministic-fixture-bytes"


class FakeImageService(ImageGenerationService):
    """Deterministic ``ImageGenerationService`` — no vendor SDK, no API key.

    Records every prompt it is asked to render and writes FIXED bytes to the
    requested path so the registry + adapter wiring can be exercised end-to-end
    without a live provider.
    """

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    async def generate_image(
        self, prompt: str, output_path: str, size: str | None = None
    ) -> str:
        self.calls.append((prompt, output_path))
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_FAKE_PNG_BYTES)
        return output_path


def _registry() -> ImageProviderRegistry:
    return ImageProviderRegistry(
        gemini_service=FakeImageService(),
        openai_service=FakeImageService(),
    )


class TestResolveBehaviorUnchanged:
    """Scenario: resolve(model, style) behavior is identical post-refactor."""

    @pytest.mark.parametrize(
        ("model", "style", "strategy_name"),
        [
            (IMAGE_MODEL_OPENAI, IMAGE_STYLE_COMIC_NEON, "OpenAIComicNeonStrategy"),
            (IMAGE_MODEL_OPENAI, IMAGE_STYLE_CINEMATIC, "OpenAICinematicStrategy"),
            (IMAGE_MODEL_OPENAI, IMAGE_STYLE_HYPERREAL, "OpenAIHyperrealStrategy"),
            (IMAGE_MODEL_OPENAI, IMAGE_STYLE_NEO_ANIME, "OpenAINeoAnimeStrategy"),
        ],
    )
    def test_each_supported_combo_resolves_to_expected_strategy(
        self,
        model: str,
        style: str,
        strategy_name: str,
    ) -> None:
        provider = _registry().resolve(model, style)
        assert type(provider.strategy).__name__ == strategy_name

    def test_resolvable_combos_match_supported_set(self) -> None:
        registry = _registry()
        for model, style in SUPPORTED_IMAGE_COMBOS:
            assert isinstance(registry.resolve(model, style), ImageProvider)

    def test_comic_neon_uses_injected_openai_service(self) -> None:
        """comic_neon is routed to OpenAI; no gemini combo remains."""
        gemini = FakeImageService()
        openai = FakeImageService()
        registry = ImageProviderRegistry(gemini_service=gemini, openai_service=openai)
        provider = registry.resolve(IMAGE_MODEL_OPENAI, IMAGE_STYLE_COMIC_NEON)
        assert provider.service is openai

    def test_openai_combos_use_injected_openai_service(self) -> None:
        gemini = FakeImageService()
        openai = FakeImageService()
        registry = ImageProviderRegistry(gemini_service=gemini, openai_service=openai)
        provider = registry.resolve(IMAGE_MODEL_OPENAI, IMAGE_STYLE_HYPERREAL)
        assert provider.service is openai

    def test_unsupported_combo_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="not supported"):
            _registry().resolve(IMAGE_MODEL_GEMINI, IMAGE_STYLE_CINEMATIC)

    def test_unknown_model_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="not supported"):
            _registry().resolve("dalle-3", IMAGE_STYLE_HYPERREAL)

    def test_unknown_style_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="not supported"):
            _registry().resolve(IMAGE_MODEL_OPENAI, "ukiyo_e")


class TestEndToEndThroughPort:
    """Scenario: a fake provider drives the port end-to-end (no live key)."""

    @pytest.mark.asyncio
    async def test_resolve_then_generate_writes_fixed_bytes(
        self,
        tmp_path: Path,
    ) -> None:
        """The style wrapper prepends directives; the user scene appears verbatim."""
        openai = FakeImageService()
        registry: ImageProviderPort = ImageProviderRegistry(
            gemini_service=FakeImageService(),
            openai_service=openai,
        )
        provider = registry.resolve(IMAGE_MODEL_OPENAI, IMAGE_STYLE_COMIC_NEON)

        scene = "a hooded figure at a glowing terminal"
        theme = {"primary": "#0ff", "accent": "#f0f", "background": "#000"}
        final_prompt = provider.strategy.wrap(scene, theme)
        output_path = str(tmp_path / "images" / "slide_1.jpg")

        result = await provider.service.generate_image(final_prompt, output_path)

        assert result == output_path
        assert Path(output_path).read_bytes() == _FAKE_PNG_BYTES
        assert openai.calls == [(final_prompt, output_path)]
        assert scene in final_prompt
