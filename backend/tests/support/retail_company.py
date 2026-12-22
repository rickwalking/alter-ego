"""A fictional retail company, to show the business pack is not about insurance."""

from __future__ import annotations

from rag_backend.domain.models.prompt_scope import PackVoice, VoiceStyle

RETAIL_VOICE = PackVoice(
    profile_name="Mercado Aurora",
    forbidden_phrases=("preço imperdível",),
    style=VoiceStyle(
        tone_formal=0.45,
        tone_conversational=0.75,
        tone_humorous=0.1,
        sentence_structure="Frase curta e direta.",
        paragraph_style="Uma frase por slide.",
        opinion_expression="Explica a regra e diz o que conferir.",
        expertise_areas=("troca de produto",),
        preferred_phrases=("nota fiscal",),
    ),
)

__all__ = ["RETAIL_VOICE"]
