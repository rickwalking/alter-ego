"""The business profile of a company created in the studio, from its answers."""

from __future__ import annotations

from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_STUDIO_V2,
    PROMPT_PACK_STUDIO_V3,
)
from rag_backend.modules.business_profile import (
    BusinessProfile,
    VoiceMode,
    studio_row_name,
)
from rag_backend.modules.studio_companies.domain.answers import (
    Speaker,
    StudioAnswers,
)
from rag_backend.modules.studio_companies.domain.colors import slide_colors

_CTA = {
    "pt": {
        "follow": "Siga {handle} para ver mais.",
        "send": "Manda para quem precisa ver isso.",
        "comment": "O que você ainda quer saber sobre isso?",
    },
    "en": {
        "follow": "Follow {handle} for more.",
        "send": "Send this to someone who needs it.",
        "comment": "What else do you want to know about this?",
    },
}
_NEVER = (
    "você sabia que",
    "no mundo de hoje",
    "transforme sua vida",
    "o segredo que ninguém conta",
    "não é só sobre",
    "descubra como",
    "em um mundo onde",
    "leve para o próximo nível",
    "did you know",
    "in today's world",
    "unlock the power",
    "take it to the next level",
)
_TONES = {
    Speaker.COMPANY: {"formal": 0.35, "conversational": 0.75, "humorous": 0.1},
    Speaker.PERSON: {"formal": 0.2, "conversational": 0.9, "humorous": 0.2},
}
_STANCES = {
    Speaker.COMPANY: "Explica o assunto como quem trabalha com ele. Não se elogia.",
    Speaker.PERSON: "Explica a quem lê, como a um amigo. Não inventa histórias.",
}
_VOICES = {
    Speaker.COMPANY: VoiceMode.INSTITUTIONAL,
    Speaker.PERSON: VoiceMode.PERSONAL,
}
_PACKS = {
    Speaker.COMPANY: PROMPT_PACK_STUDIO_V3,
    Speaker.PERSON: PROMPT_PACK_STUDIO_V2,
}


def studio_profile(key: str, answers: StudioAnswers) -> BusinessProfile:
    """The profile new carousels of the company are stored with.

    It may publish, but only on a channel the company connected itself: every other way
    out asks the deployment's own profile, which is never this one.
    """
    colors, speaker = slide_colors(answers.colors), answers.speaker
    handle = answers.handle
    return BusinessProfile.model_validate({
        "schema_version": 1,
        "key": key,
        "display_name": answers.name,
        "status": "active",
        "identity": {
            "voice_mode": _VOICES[speaker],
            "persona_name": studio_row_name(key),
            "creator_name": answers.name,
            "handle": handle.removeprefix("@") if handle else None,
        },
        "locales": ["pt-BR", "en"],
        "persona": {
            "tone_attributes": _TONES[speaker],
            "sentence_structure_preferences": (
                "Frase curta e direta. Uma ideia por frase. Verbo no presente."
            ),
            "paragraph_style": "Uma ou duas frases por slide.",
            "opinion_expression": _STANCES[speaker],
            "expertise_areas": [answers.about],
            "forbidden_phrases": _NEVER,
        },
        "editorial": {
            "modes": ["educational", "news_analysis", "curiosities"],
            "default_mode": "educational",
            "prompt_pack": _PACKS[speaker],
            "audience": answers.audience,
            "topics": [answers.about],
            "cta": _CTA,
        },
        "sources": {"require_citation_per_claim": True},
        "visual": {
            "template": "etiqueta",
            "palette": colors.palette,
            "shades": colors.shades,
            "fonts": {"type": "Gabarito", "hand": "Gochi Hand"},
        },
        "gates": {"slop": "blocking", "compliance": "none"},
        "publication": {"enabled": True},
    })


__all__ = ["studio_profile"]
