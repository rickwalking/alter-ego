"""The approved insurance copy, as the pipeline hands it to the renderer."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel.nodes.export import (
    BilingualExportConfig,
    render_language,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.services.carousel.types import (
    SlideData,
    slides_data_for_language,
)
from rag_backend.application.services.carousel_template import CarouselTemplateBuilder
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.protocols import ExportConfig
from rag_backend.infrastructure.external.playwright_export import (
    PlaywrightExportService,
)
from rag_backend.infrastructure.external.playwright_geometry import (
    GeometryViolation,
    PlaywrightExportPreflightError,
)
from rag_backend.modules.business_profile import deployed_profile
from tests.support.insurance_deployment import insurance_project

MODE = "educational"
MARK = "seguros-de-vida-mark.svg"
PUBLIC = Path(__file__).resolve().parents[3] / "frontend/public"


def visual(key: str, *labels: tuple[str, str]) -> dict[str, object]:
    """An object choice with its labels in both languages."""
    return {"object": key, "labels": [{"pt": pt, "en": en} for pt, en in labels]}


def _cite(label: str) -> dict[str, str]:
    return {"source_id": "S1", "label": label}


def _points(*texts: tuple[str, str]) -> list[dict[str, str]]:
    return [{"icon_name": "eye", "title": title, "body": body} for title, body in texts]


def reference_slides() -> list[SlideData]:
    """The eight slides of ``docs/design/business-profiles/slides``."""
    slides = [
        SlideData(
            1,
            "intro",
            "O nome no seu seguro ainda é o certo?",
            "Quem recebe é quem está escrito na apólice.",
            visual=visual("lunchbox", ("Bia", "Bia"), ("Rodrigo", "Rodrigo")),
        ),
        SlideData(
            2,
            "summary",
            "O que esse nome decide",
            "",
            summary_points=_points(
                ("O dinheiro vai para quem você escolheu.", ""),
                ("A lei escolhe por você.", ""),
                ("A seguradora precisa ficar sabendo.", ""),
            ),
            visual=visual(
                "tags", ("tem nome", "named"), ("não tem", "blank"), ("mudou", "moved")
            ),
        ),
        SlideData(
            3,
            "content",
            "Você escolhe quem recebe",
            "Cônjuge, filho, mãe, amigo. A indicação é livre e, em regra, pode mudar depois.",
            visual=visual("mugs", ("Bia", "Bia"), ("Téo", "Téo"), ("vó Lu", "gran Lu")),
            citation=_cite("Lei 15.040/2024, arts. 113 e 114"),
        ),
        SlideData(
            4,
            "content",
            "Sem nome, a lei divide",
            "Acontece também quando a pessoa indicada morreu antes e ninguém atualizou.",
            visual=visual("torn_label", ("metade", "half"), ("o resto", "the rest")),
            citation=_cite("Lei 15.040/2024, art. 115"),
        ),
        SlideData(
            5,
            "content",
            "Não é herança",
            "O valor pago por morte fica fora da herança e não pode ser penhorado.",
            visual=visual("folder", ("inventário", "probate"), ("Bia", "Bia")),
            citation=_cite("Lei 15.040/2024, arts. 116 e 122"),
        ),
        SlideData(
            6,
            "content",
            "Trocou o nome? Avise.",
            "Se a seguradora não souber da troca e pagar à pessoa antiga, o pagamento vale.",
            visual=visual("envelope", ("a seguradora", "the insurer")),
            citation=_cite("Lei 15.040/2024, art. 114, parágrafo único"),
        ),
        SlideData(
            7,
            "summary",
            "Confira o seu hoje",
            "",
            summary_points=_points(
                (
                    "Ache a apólice",
                    "E-mail, aplicativo da seguradora ou o RH da empresa.",
                ),
                (
                    "Leia o beneficiário",
                    "Nome completo, sem apelido e sem campo vazio.",
                ),
                ("Peça a troca por escrito", "E guarde a confirmação da seguradora."),
            ),
        ),
        SlideData(
            8,
            "cta",
            "Manda para essa pessoa",
            "",
            visual=visual(
                "label", ("quem divide", "who shares"), ("a casa comigo", "my home")
            ),
        ),
    ]
    slides[2].translation_en = {
        "heading": "You choose who receives it",
        "body": "Spouse, child, mother, friend.",
    }
    return slides


def etiqueta_project(mode: str = MODE, goal: str = "send") -> CarouselProject:
    """An insurance carousel; call after ``serve_insurance``."""
    return insurance_project(
        content_mode=mode,
        presentation_policy_version=create_time_policy_version(mode),
        cta_goal=goal,
    )


def deck_page(slides: list[SlideData], language: str = "pt", mode: str = MODE) -> str:
    """The page the exporter opens, through the real design step."""
    return page_for(etiqueta_project(mode), slides, language)


def page_for(project: CarouselProject, slides: list[SlideData], language: str) -> str:
    """The page of ``slides`` for ``project``."""
    return run_design(
        project,
        slides_data_for_language(slides, language),
        template=CarouselTemplateBuilder(),
        language=language,
    )


async def export_deck(page: str, folder: Path, *, hd: bool = False) -> list[str]:
    """Export ``page`` as the insurance deployment does, with its slop gate on."""
    images = folder / "images"
    images.mkdir(parents=True, exist_ok=True)
    (images / MARK).write_bytes((PUBLIC / MARK).read_bytes())
    visual = deployed_profile().visual
    colors = (*visual.palette.values(), *visual.shades.values())
    config = ExportConfig(hd=hd, template="etiqueta", slop_colors=colors)
    return await PlaywrightExportService.export_slides(page, str(folder), config)


async def export_violations(page: str, folder: Path) -> tuple[GeometryViolation, ...]:
    """What stops the export of ``page``."""
    with pytest.raises(PlaywrightExportPreflightError) as caught:
        await export_deck(page, folder)
    assert caught.value.report is not None
    return caught.value.report.violations


async def export_configs(project: CarouselProject, folder: Path) -> list[ExportConfig]:
    """What the exporter is told for the standard and the HD slides."""
    export = AsyncMock()
    export.export_slides = AsyncMock(return_value=[])
    await render_language(
        BilingualExportConfig(
            project=project,
            slides_data=reference_slides(),
            pt_html="",
            output_dir=folder,
            export=export,
            pdf_builder=MagicMock(),
            language="en",
            html_content="",
        )
    )
    return [item.kwargs["config"] for item in export.export_slides.mock_calls]


__all__ = [
    "MARK",
    "PUBLIC",
    "deck_page",
    "etiqueta_project",
    "export_configs",
    "export_deck",
    "export_violations",
    "page_for",
    "reference_slides",
    "visual",
]
