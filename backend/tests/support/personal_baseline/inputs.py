"""Fixed inputs of the baseline: one deck per content mode, in PT and EN.

The creator fields stay empty on purpose, so the built-in personal name, handle,
site and avatar are part of what is frozen.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_rubric import CarouselRubric
from rag_backend.domain.models.news_quote import NewsQuote
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.rubric import EvaluationMethod, ScoringScale

MODE_NEWS = "news_analysis"
MODE_POV = "pov"
MODE_POV_NEWS = "pov_news"
MODES = (MODE_NEWS, MODE_POV, MODE_POV_NEWS)
LANGUAGES = ("pt", "en")

_NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
_PROJECT_ID = UUID("00000000-0000-4000-8000-000000000001")
_PHOTO_ID = UUID("00000000-0000-4000-8000-000000000002")
_THESIS = "Agentes em paralelo não são ganho de código, são gargalo de revisão."
_CONTRACTS = {
    MODE_NEWS: ("hero_lower_third_v4", 7),
    MODE_POV: ("pov_hook_v1", 9),
    MODE_POV_NEWS: ("pov_hook_v1", 9),
}
QUOTE = NewsQuote(
    quote_id="q1",
    url="https://x.com/example_dev/status/1",
    handle="example_dev",
    name="Example Dev",
    excerpt="I ran hundreds of cloud agents in parallel in one day",
    lang_original="en",
    text_pt="Em um só dia, rodei centenas de agentes em paralelo.",
    text_en="In one day I ran hundreds of agents in parallel.",
)
SOURCES = [
    {
        "title": "Relatório de agentes",
        "content": "Equipes rodam agentes em paralelo e esperam pela revisão.",
        "source_type": "document",
    }
]


def personal_project(mode: str) -> CarouselProject:
    """A project of ``mode`` as the pipeline receives it."""
    version, slide_count = _CONTRACTS[mode]
    project = CarouselProject(
        id=_PROJECT_ID,
        topic="Agentes de IA em paralelo",
        audience="Desenvolvedores",
        niche="Agentes de IA",
        title="Agentes em paralelo travam na revisão",
        caption="Quem revisa tudo isso? #ia #agentes",
        caption_en="Who reviews all of this? #ai #agents",
        presentation_policy_version=version,
        slide_count=slide_count,
        created_at=_NOW,
        updated_at=_NOW,
    )
    if mode == MODE_NEWS:
        return project
    project.content_mode = mode
    project.pov_thesis = _THESIS
    project.pov_personal_proof = "Revisei 40 PRs de agentes em uma semana."
    project.pov_format = "opiniao"
    project.cta_goal = "follow"
    project.hook_asset_id = _PHOTO_ID
    project.hook_asset_staged_path = "assets/creators/hook.webp"
    if mode == MODE_POV_NEWS:
        project.pov_quotes = (QUOTE,)
        project.pov_sources = (QUOTE.url, "https://example.com/news")
    return project


def personal_persona() -> PersonaProfile:
    """The default persona plus phrases, so every prompt block has content."""
    return PersonaProfile(
        id=UUID("00000000-0000-4000-8000-000000000003"),
        writing_samples=["O modelo acertou. O processo não."],
        forbidden_phrases=["no mundo de hoje"],
        preferred_phrases=["na prática"],
        created_at=_NOW,
        updated_at=_NOW,
    )


def personal_rubric() -> CarouselRubric:
    """A one-criterion rubric that carries both prompt placeholders."""
    return CarouselRubric(
        id="rubric-1",
        name="Qualidade do carrossel",
        criteria=(
            {
                "id": "clarity",
                "name": "Clareza",
                "description": "Uma ideia por slide.",
                "weight": 1.0,
                "evaluation_method": EvaluationMethod.AI_AUTO,
                "min_threshold": 7.0,
                "scoring_scale": ScoringScale.SCORE_1_10,
                "prompt_template": "Leia {content} e compare com {sources}.",
            },
        ),
    )


@dataclass(frozen=True)
class SlideCopy:
    """One slide's fixed heading and body per language."""

    pt: tuple[str, str]
    en: tuple[str, str]


SLIDE_COPY = (
    SlideCopy(
        ("Quem revisa cem agentes?", "O código chega antes da leitura."),
        ("Who reviews a hundred agents?", "Code lands before anyone reads it."),
    ),
    SlideCopy(
        ("A fila mudou de lugar", "Antes faltava código. Agora falta **atenção**."),
        ("The queue moved", "Code used to be scarce. Now it is **attention**."),
    ),
    SlideCopy(
        ("Revisar é o trabalho", "Eu prefiro dois agentes lidos a vinte ignorados."),
        ("Reviewing is the job", "I prefer two agents read over twenty ignored."),
    ),
    SlideCopy(
        ("Limite o que roda junto", "Abra só o que cabe na sua tarde."),
        ("Cap what runs together", "Open only what fits your afternoon."),
    ),
    SlideCopy(
        ("Peça mudanças pequenas", "Um diff de `200` linhas ainda é lido."),
        ("Ask for small changes", "A `200` line diff still gets read."),
    ),
    SlideCopy(
        ("Teste antes de ler", "A máquina recusa primeiro o que está quebrado."),
        ("Test before reading", "Let the machine reject broken work first."),
    ),
    SlideCopy(
        ("Mais rápido também erra", "Velocidade sem leitura só adianta o conserto."),
        ("Faster still fails", "Speed without reading only brings the fix forward."),
    ),
    SlideCopy(
        ("Salve antes de abrir outro", "Confira na próxima rodada."),
        ("Save before opening another", "Check it on the next run."),
    ),
    SlideCopy(("Siga para continuar", ""), ("Follow for more", "")),
)

__all__ = [
    "LANGUAGES",
    "MODES",
    "MODE_NEWS",
    "MODE_POV",
    "MODE_POV_NEWS",
    "QUOTE",
    "SLIDE_COPY",
    "SOURCES",
    "SlideCopy",
    "personal_persona",
    "personal_project",
    "personal_rubric",
]
