"""A persona's texts are asked for in its own subject, not in the owner's trade.

Gherkin: tests/features/captions_by_persona_ae0788.feature
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from rag_backend.agents.prompts.pack_manifest import load_pack, scope_prompt
from rag_backend.agents.prompts.registry import PROMPTS_DIR
from rag_backend.application.services.carousel_template.prompts import (
    build_caption_prompt,
    project_prompts,
)
from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_AUTHOR,
    PROMPT_PACK_BUSINESS_V1,
    PROMPT_PACK_LEGACY,
    PromptCapability,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.prompt_scope import PromptScope
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project

pytestmark = pytest.mark.unit

MODES = ("news_analysis", "pov", "pov_news")
HEADINGS = [(1, "O erro começou na massa"), (2, "Misture menos")]
TOPIC = "Bolo de fubá que não sola"
AUDIENCE = "Quem faz bolo em casa"
BAKER = {"name": "Dona Célia", "handle": "@donacelia.bolos"}
OWNER_TRADE = (
    "constrói com IA",
    "constrói software",
    "constroi software",
    "builds with AI",
    "quem programa",
    "desenvolve software",
    "desenvolvimento de software",
    "um dev ",
    "para quem desenvolve",
    "o agente passa",
    "agente distraído",
    "notícia de tecnologia",
    "uma notícia de IA",
    "Radar IA",
    "#inteligenciaartificial",
    "#programacao",
    "IA para programadores",
)


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _project(
    mode: str, identity: dict[str, object] | None, company: str | None = None
) -> CarouselProject:
    return replace(
        new_project(company),
        content_mode=mode,
        topic=TOPIC,
        audience=AUDIENCE,
        title="Bolo de fubá",
        pov_thesis="Bolo solado é massa batida demais",
        author_identity=identity,
    )


@pytest.mark.parametrize("mode", MODES)
def test_a_personas_caption_takes_its_subject_from_the_carousel(mode: str) -> None:
    """Scenario: A persona's caption takes its subject from the carousel"""
    prompt = build_caption_prompt(_project(mode, dict(BAKER)), HEADINGS)

    assert f"Tema: {TOPIC}\n" in prompt.text
    assert f"Público: {AUDIENCE}\n" in prompt.text
    assert "O erro começou na massa" in prompt.text
    assert "todas sobre o assunto" in prompt.text
    assert not [each for each in OWNER_TRADE if each in prompt.text]
    assert prompt.trace["prompt_pack"] == PROMPT_PACK_AUTHOR


def test_no_text_of_a_persona_is_asked_for_as_a_developers() -> None:
    """Scenario: No text of a persona is asked for as a developer's"""
    own = [
        prompt
        for prompt in load_pack(PROMPT_PACK_AUTHOR).prompts
        if prompt.capability != PromptCapability.TRANSLATION
        and not prompt.capability.endswith("_fixed")
    ]
    found = {
        prompt.path: each
        for prompt in own
        for each in OWNER_TRADE
        if each in (PROMPTS_DIR / prompt.path).read_text(encoding="utf-8")
    }

    assert found == {}
    assert len(own) == len(MODES) * 4


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("identity", [None, {"name": "Pedro", "owns_studio": True}])
def test_the_owners_texts_are_asked_for_as_before(
    mode: str, identity: dict[str, object] | None
) -> None:
    """Scenario: The owner's texts are asked for as before"""
    project = _project(mode, identity)
    prompt = build_caption_prompt(project, HEADINGS)

    assert "#inteligenciaartificial" in prompt.text
    assert TOPIC not in prompt.text
    assert prompt.trace["prompt_pack"] == PROMPT_PACK_LEGACY
    assert project_prompts(project) == PromptScope(mode=mode)


@pytest.mark.parametrize("mode", MODES)
def test_both_packs_serve_the_same_requests(mode: str) -> None:
    """Scenario: No text of a persona is asked for as a developer's"""
    served = [
        {(each.capability, each.mode) for each in load_pack(name).prompts}
        for name in (PROMPT_PACK_AUTHOR, PROMPT_PACK_LEGACY)
    ]
    scope = PromptScope(mode=mode, other_author=True)

    assert served[0] == served[1]
    assert scope.pack == PROMPT_PACK_LEGACY
    outline = scope_prompt(scope, PromptCapability.OUTLINE)
    assert outline.domain == "carousel_author"


def test_a_company_keeps_its_own_prompts() -> None:
    """Scenario: A company keeps its own prompts"""
    scope = project_prompts(_project("educational", dict(BAKER), TEST_COMPANY))

    assert scope.other_author
    assert scope.prompt_files == scope.pack != PROMPT_PACK_LEGACY
    kept = PromptScope(pack=PROMPT_PACK_BUSINESS_V1, other_author=True)
    assert kept.prompt_files == PROMPT_PACK_BUSINESS_V1
