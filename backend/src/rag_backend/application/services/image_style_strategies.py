"""Image style strategies.

Each strategy implements `ImageStyleStrategy` and turns an LLM-produced
scene description into a provider- and style-specific prompt. Strategies
never rewrite the scene text — they prepend directives and let the
user-owned scene appear verbatim at the end. This keeps the contract
documented in `tests/features/image_generation_provider.feature`.

``IMAGE_STRATEGY_REGISTRY`` maps every supported ``(image_model, image_style)`` combo to
exactly one strategy class. Both the prompt renderer and the provider registry consume
it, so a light palette can no longer fall back to the dark neon default because two maps
disagreed. Its keys must equal ``SUPPORTED_IMAGE_COMBOS`` (guarded by a contract test);
POV point slides use the flat-editorial illustration.
"""

from collections.abc import Mapping

from rag_backend.application.services.carousel_template.prompts import (
    image_style_text,
)
from rag_backend.application.services.carousel_template.theme_mode import (
    is_light_background,
)
from rag_backend.domain.constants import (
    IMAGE_MODEL_OPENAI,
    IMAGE_STYLE_CINEMATIC,
    IMAGE_STYLE_COMIC_NEON,
    IMAGE_STYLE_FLAT_EDITORIAL,
    IMAGE_STYLE_HYPERREAL,
    IMAGE_STYLE_NEO_ANIME,
    IMAGE_STYLE_PHOTO_EDITORIAL,
    IMAGE_STYLE_POV_EDITORIAL,
)
from rag_backend.domain.constants.image_style_prompts import PHOTO_EDITORIAL_PROMPT
from rag_backend.domain.protocols import ImageStyleStrategy

_TALL_FRAME = (
    "Tall portrait picture for a 4:5 slide. The scene fills the whole frame, edge "
    "to edge: no black bars, no letterbox, no border, no frame, no empty band. Keep "
    "the main subject large and complete in the upper two thirds; the lower third is "
    "calmer, because text is written over it. "
)
_WIDE_WORDS = (
    ("Wide panoramic 3:1 ratio. ", ""),
    ("anamorphic 2.39:1 composition", "vertical composition"),
    ("dynamic wide composition", "dynamic vertical composition"),
    (" Wide panoramic 3:1 composition. ", " "),
    ("generous negative space, soft paper grain", "soft paper grain"),
    (" matte fills, generous negative space.", " matte fills."),
)
_SCENE_LABEL = "Scene: "


def tall_picture_prompt(prompt: str) -> str:
    """The same style for a tall picture that fills its slide.

    The styles were written for a wide band above the text. Their words for a wide
    frame make the model paint cinema bars into a tall picture, so they are taken out.
    """
    style, label, scene = prompt.partition(_SCENE_LABEL)
    for wide, tall in _WIDE_WORDS:
        style = style.replace(wide, tall)
    return f"{style}{_TALL_FRAME}{label}{scene}"


def _palette_fragment(theme: Mapping[str, str]) -> str:
    """Render a single line referencing the project's palette.

    Kept in one place so every strategy speaks the same palette vocabulary.
    Missing keys degrade to empty strings instead of KeyError so a partial
    theme doesn't break image generation.
    """
    primary = theme.get("primary", "")
    accent = theme.get("accent", "")
    background = theme.get("background", "")
    return (
        f"Dark background ({background}) with {primary} and {accent} "
        "neon glow accents, subtle radial light bloom."
    )


def _editorial_palette_fragment(theme: Mapping[str, str]) -> str:
    """Render the palette line for the light/editorial strategy.

    The light counterpart of :func:`_palette_fragment`: a light background
    carrying the primary as ink and the accent as a highlight, with no neon
    glow. Missing keys degrade to empty strings, matching the dark fragment.
    """
    primary = theme.get("primary", "")
    accent = theme.get("accent", "")
    background = theme.get("background", "")
    return (
        f"Light background ({background}) with {primary} ink and {accent} "
        "highlights, matte fills, generous negative space."
    )


class OpenAIComicNeonStrategy(ImageStyleStrategy):
    """Comic/manga cyberpunk preset, served by gpt-image-2.

    Formerly ``GeminiComicNeonStrategy`` — prod intentionally has no Gemini
    key, so the style moved providers. The prompt text is byte-identical to
    the Gemini-era original except for the brand/likeness ALSO STRICT block
    every OpenAI preset carries, keeping the visual identity intact.
    """

    @staticmethod
    def wrap(scene: str, theme: Mapping[str, str]) -> str:
        return (
            "Comic/manga style illustration, cyberpunk/sci-fi tech aesthetic, "
            "bold outlines, detailed crosshatching shading, dynamic composition. "
            "Wide panoramic 3:1 ratio. "
            "STRICT: no text, no words, no letters, no labels, no speech bubbles, "
            "no signs, no captions, no code readable as text — purely visual. "
            "ALSO STRICT: no real-world brand names, no celebrity or CEO "
            "likenesses, no company logos. Use generic analogies only. "
            f"{_palette_fragment(theme)} "
            "Concrete tech scene only — acceptable elements: monitors, terminals, "
            "code streams as abstract glowing glyphs, holographic UI panels, "
            "circuit boards, neon cityscapes, robots, hooded figures, servers, "
            "data pipelines, abstract geometric networks. "
            "No traditional/dojo/warm-lighting/black-and-white/grid-panel layouts. "
            f"Scene: {scene.strip()}"
        )


class OpenAICinematicStrategy(ImageStyleStrategy):
    """Blade Runner / cinematic photoreal preset for gpt-image-2."""

    @staticmethod
    def wrap(scene: str, theme: Mapping[str, str]) -> str:
        return (
            "Cinematic photoreal still frame, anamorphic 2.39:1 composition, "
            "shallow depth of field, volumetric haze, practical neon lighting, "
            "Roger Deakins / Blade Runner 2049 mood — moody, high-contrast, "
            "desaturated base with neon bloom in key lights. "
            "STRICT: no readable text, no logos, no captions, no UI labels, "
            "no watermarks — purely visual storytelling. "
            "ALSO STRICT: no real-world brand names, no celebrity or CEO "
            "likenesses, no company logos, no identifiable product packaging. "
            "Use generic analogies: a rocket ship instead of a named rocket, "
            "a sleek sedan instead of a Tesla, a server room instead of a "
            "named data center, an abstract tech campus instead of a known HQ. "
            f"{_palette_fragment(theme)} "
            f"Scene: {scene.strip()}"
        )


class OpenAIHyperrealStrategy(ImageStyleStrategy):
    """Graphic-novel hyperreal preset — the bake-off winner for gpt-image-2.

    Hyperreal illustration with heavy ink, painterly textures, a touch of
    grain. Keeps the cyberpunk palette but reads more like a comic splash
    page than a photo.
    """

    @staticmethod
    def wrap(scene: str, theme: Mapping[str, str]) -> str:
        return (
            "Hyperreal illustration, graphic-novel splash page aesthetic, "
            "painterly digital ink, heavy chiaroscuro, subtle film grain, "
            "precise anatomy, intricate material detail (metal, glass, "
            "fabric, circuitry), dynamic wide composition. "
            "STRICT: no readable text, no logos, no captions, no UI labels, "
            "no speech bubbles — purely visual. "
            "ALSO STRICT: no real-world brand names, no celebrity or CEO "
            "likenesses, no company logos. Use generic analogies only. "
            f"{_palette_fragment(theme)} "
            f"Scene: {scene.strip()}"
        )


class OpenAIFlatEditorialStrategy(ImageStyleStrategy):
    """Flat editorial vector preset for gpt-image-2.

    The light/editorial counterpart to the dark neon presets: matte vector
    illustration on a light ground, paired with the light palettes
    (risograph, paper_editorial, clinical_mint). Uses the light palette
    fragment so the prompt does not contradict a light background.
    """

    @staticmethod
    def wrap(scene: str, theme: Mapping[str, str]) -> str:
        return (
            "Flat editorial vector illustration, single-weight line art, "
            "matte fills, generous negative space, soft paper grain, calm "
            "magazine-explainer mood. Wide panoramic 3:1 composition. "
            "STRICT: no readable text, no logos, no captions, no UI labels, "
            "no speech bubbles — purely visual. "
            "ALSO STRICT: no real-world brand names, no celebrity or CEO "
            "likenesses, no company logos. Use generic analogies only. "
            f"{_editorial_palette_fragment(theme)} "
            f"Scene: {scene.strip()}"
        )


class OpenAINeoAnimeStrategy(ImageStyleStrategy):
    """Ghost in the Shell / Akira cel-animated preset for gpt-image-2."""

    @staticmethod
    def wrap(scene: str, theme: Mapping[str, str]) -> str:
        return (
            "Cel-animated feature film still, neo-anime aesthetic in the "
            "spirit of Ghost in the Shell and Akira, crisp inked linework, "
            "flat color fills with airbrushed gradients, hand-painted "
            "background mattes, rim-lit characters against neon city haze. "
            "STRICT: no readable text, no logos, no captions, no UI labels, "
            "no speech bubbles — purely visual. "
            "ALSO STRICT: no real-world brand names, no celebrity or CEO "
            "likenesses, no company logos. Use generic analogies only. "
            "SAFETY: any characters are fully clothed, modest, and "
            "professional; no sexual, suggestive, or nudity content "
            "(avoids anime-style output-moderation false positives). "
            f"{_palette_fragment(theme)} "
            f"Scene: {scene.strip()}"
        )


class OpenAIPhotoEditorialStrategy(ImageStyleStrategy):
    """A realistic editorial photograph, as dark or light as the palette."""

    @staticmethod
    def wrap(scene: str, theme: Mapping[str, str]) -> str:
        background = theme.get("background", "")
        look = image_style_text(
            PHOTO_EDITORIAL_PROMPT,
            {
                "ground": "light" if is_light_background(background) else "dark",
                "background": background,
                "accent": theme.get("accent", ""),
            },
        )
        return f"{look} {_SCENE_LABEL}{scene.strip()}"


IMAGE_STRATEGY_REGISTRY: dict[tuple[str, str], type[ImageStyleStrategy]] = {
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_COMIC_NEON): OpenAIComicNeonStrategy,
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_CINEMATIC): OpenAICinematicStrategy,
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_HYPERREAL): OpenAIHyperrealStrategy,
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_NEO_ANIME): OpenAINeoAnimeStrategy,
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_FLAT_EDITORIAL): OpenAIFlatEditorialStrategy,
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_POV_EDITORIAL): OpenAIFlatEditorialStrategy,
    (IMAGE_MODEL_OPENAI, IMAGE_STYLE_PHOTO_EDITORIAL): OpenAIPhotoEditorialStrategy,
}
