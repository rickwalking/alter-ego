"""What a persona and a source may decide in the added modes.

Gherkin: tests/features/studio_modes_ae0784.feature
"""

from __future__ import annotations

import re
from dataclasses import replace

import pytest

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.persona_agent import PersonaAgent
from rag_backend.agents.prompts.registry import render_scoped_prompt
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
    brief_for_project,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.services.carousel_template.prompts import (
    CaptionSource,
    caption_prompt,
    project_prompts,
)
from rag_backend.domain.constants.prompt_packs import (
    PROMPT_PACK_AUTHOR,
    PROMPT_PACK_PERSONAL_V1,
    PromptCapability,
)
from rag_backend.domain.kept_facts import FactChanges
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.pov_prompts import SlidePolicyContext
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.domain.models.spoken_slide import SpokenSlide
from rag_backend.domain.research_corrections import corrections_text
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from tests.unit.llm_fakes_ae0391 import FakeChat

pytestmark = pytest.mark.unit

ADDED = ("educational", "story", "curiosities")
HABIT = "Pares Mito versus Fato em todo slide."
TITLE, POINT = "O aqueduto levava água", "A água vinha do rio Carioca"
KEEPS = "Mantenha todos os fatos, nomes, datas, números, condições e a ordem deles"
REFUSES = "pares de mito e fato"
LEGACY_ORDER = "with strong opinions, personal anecdotes"
MUSEUM = {
    "title": "O aqueduto",
    "url": "https://www.museu.example/aqueduto",
    "content": "A obra acabou em 1750.",
}
GIVEN = {"title": "Artigo de referência", "content": "Texto lido."}


def _persona(**fields: object) -> PersonaProfile:
    values: dict[str, object] = {
        "id": "p",
        "name": "Lia",
        "sentence_structure_preferences": HABIT,
        "forbidden_phrases": ["arrasta pro lado"],
        **fields,
    }
    return PersonaProfile(**values)


class _Model:
    def __init__(self, rewrite: str = '{"overall": 80}') -> None:
        self.rewrite = rewrite
        self.prompts: list[str] = []

    def reply(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if "long_form_notes" in prompt:
            return '{"draft_text": "A água descia.", "long_form_notes": "n"}'
        return self.rewrite


def _brief(mode: str) -> ContentModeBrief:
    return brief_for_project(
        CarouselProject(
            topic="t",
            audience="a",
            niche="n",
            content_mode=mode,
            presentation_policy_version=create_time_policy_version(mode),
        )
    )


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


# Scenario: The mode decides the structure and the persona the voice
@pytest.mark.parametrize("mode", ADDED)
async def test_the_guide_leaves_the_structure_alone(mode: str) -> None:
    model = _Model()
    agent = PersonaAgent(
        _persona(), FakeChat(reply=model.reply), PromptScope(mode=mode)
    )
    guide = _flat(agent.style_guide())
    assert KEEPS in guide
    assert REFUSES in guide
    assert "arrasta pro lado" in guide
    assert LEGACY_ORDER not in guide
    assert guide.index(HABIT) < guide.index(REFUSES)
    await agent.evaluate_match("A água descia.")
    asked = _flat(model.prompts[-1])
    assert "não baixa nenhuma nota" in asked
    assert "A água descia." in asked


# Scenario: The mode decides the structure and the persona the voice
async def test_a_persona_without_preferences_and_a_blank_text() -> None:
    model = _Model()
    blank = _persona(
        sentence_structure_preferences="", paragraph_style=" ", opinion_expression=""
    )
    agent = PersonaAgent(blank, FakeChat(reply=model.reply), PromptScope(mode="story"))
    assert "Sem preferência." in agent.style_guide()
    assert await agent.enforce(" ") == " "
    assert model.prompts == []


async def _draft(
    model: _Model, mode: str, persona: PersonaProfile
) -> dict[str, object]:
    get_ai_response_cache().clear()
    brief = _brief(mode)
    return await ContentDraftAgent(FakeChat(reply=model.reply)).draft_slide(
        2,
        TITLE,
        [POINT],
        persona=persona,
        policy=SlidePolicyContext(
            policy_version=brief.policy.version,
            slide_count=brief.policy.slide_count,
            role=brief.policy.slides[1].role or "",
            prompts=brief.prompts,
        ),
    )


async def _requests(mode: str, persona: PersonaProfile) -> list[str]:
    model = _Model()
    await _draft(model, mode, persona)
    return model.prompts


# Scenario: The mode decides the structure and the persona the voice
async def test_the_rewriter_knows_what_the_slide_is_about() -> None:
    asked = (await _requests("story", _persona()))[-1]
    assert f"CONTEXT: {TITLE}\n{POINT}\n" in asked
    assert KEEPS in _flat(asked)


# Scenario: The slide is written in the voice of its persona
@pytest.mark.parametrize("mode", ADDED)
async def test_the_writer_hears_the_persona(mode: str) -> None:
    sample = "Repara, gente: a massa pede calma."
    asked = (await _requests(mode, _persona(writing_samples=[sample])))[0]
    assert "long_form_notes" in asked
    assert sample in asked
    assert "Escreva o texto e cada ponto do jeito que ela fala" in _flat(asked)
    assert "são anotações, não o texto" in _flat(asked)


# Scenario: A story slide tells something that happened
async def test_the_writer_does_not_say_the_title_again() -> None:
    asked = _flat((await _requests("story", _persona()))[0])
    assert "O texto começa pelo detalhe concreto" in asked
    assert "nem o mesmo fato duas vezes" in asked


# Scenario: A slide without the voice is said again
async def test_the_second_try_is_told_what_was_wrong() -> None:
    model = _Model()
    llm = FakeChat(reply=model.reply)
    agent = PersonaAgent(_persona(), llm, PromptScope(mode="story"))
    slide = SpokenSlide(title=TITLE, facts=(POINT,), texts_json='{"body": "Oi"}')
    await agent.say_again(slide)
    changes = FactChanges(("Carioca",), ("Tijuca",))
    again = replace(slide, tried="a primeira", changes=changes, excess=("body: 9/4",))
    await agent.say_again(again)
    first, second = model.prompts
    assert "não serviu" not in first
    for told in ("a primeira", "Carioca", "Tijuca", POINT, "body: 9/4"):
        assert told in second


# Scenario: A rewrite keeps the names and the numbers
@pytest.mark.parametrize(
    ("answer", "kept"),
    [("Repara: a água descia.", True), ("A água descia em 1750.", False)],
)
async def test_a_rewrite_with_a_new_number_is_left_out(answer: str, kept: bool) -> None:
    get_ai_response_cache().clear()
    model = _Model(answer)
    draft = await _draft(model, "story", _persona())
    assert draft["draft_text"] == (answer if kept else "A água descia.")


# Scenario: The personas of the older modes keep their guide
async def test_a_news_carousel_is_rewritten_as_before() -> None:
    asked = (await _requests("news_analysis", _persona()))[-1]
    assert "CONTEXT: \n" in asked
    assert LEGACY_ORDER in _flat(asked)


# Scenario: The outline can weigh its sources
@pytest.mark.parametrize(
    ("mode", "first"),
    [
        ("educational", "[S1] Origem: O aqueduto | museu.example\nA obra"),
        ("curiosities", "[S1] Origem: O aqueduto | museu.example\nA obra"),
        ("story", "Origem: O aqueduto | museu.example\nA obra"),
        ("news_analysis", "[Source: https://www.museu.example/aqueduto]\nA obra"),
    ],
)
def test_each_source_says_where_it_was_read(mode: str, first: str) -> None:
    given = EditorialWorkflowStartInput(
        topic="t", audience="a", brief="b", sources=[dict(MUSEUM), dict(GIVEN)]
    )
    request = ModeOutlineRequest(workflow_input=given, brief=_brief(mode))
    texts = request.source_texts()
    assert texts[0].startswith(first)
    assert "Origem" not in texts[1]


# Scenario: A video or a post is the last source
@pytest.mark.parametrize(
    ("url", "marked"),
    [
        ("https://www.tiktok.com/@a/video/1", True),
        ("https://br.pinterest.com/pin/1", True),
        ("https://pinterest.com.br/pin/1", True),
        ("https://youtu.be/1", True),
        ("https://x.com/a/status/1", True),
        ("https://www.museu.example/x", False),
        ("https://www.fiocruz.gov.br/x", False),
        ("https://facebook.museu.org.br/x", False),
    ],
)
def test_a_post_is_marked_as_the_last_resort(url: str, marked: bool) -> None:
    given = EditorialWorkflowStartInput(
        topic="t", audience="a", brief="b", sources=[{**MUSEUM, "url": url}]
    )
    request = ModeOutlineRequest(workflow_input=given, brief=_brief("curiosities"))
    assert ("último recurso" in request.source_texts()[0]) is marked


# Scenario: The reader is not put into the story
@pytest.mark.parametrize("mode", ["story", "curiosities"])
def test_the_cover_tells_who_did_it(mode: str) -> None:
    values: dict[str, object] = {
        "topic": "t",
        "audience": "a",
        "brief": "b",
        "sources": "s",
    }
    scope = PromptScope(mode=mode)
    text = _flat(render_scoped_prompt(scope, PromptCapability.HOOK, values).text)
    assert 'nunca "você vê"' in text
    assert "põe quem lê dentro da história" not in text


# Scenario: The outline can weigh its sources
@pytest.mark.parametrize("mode", ADDED)
def test_the_outline_never_takes_both_versions(mode: str) -> None:
    roles = tuple(slide.role or "" for slide in _brief(mode).policy.slides)
    values: dict[str, object] = {
        "topic": "t",
        "audience": "a",
        "sources": "s",
        "roles": roles,
        "slide_count": len(roles),
        "locale": "pt",
        "phase": "outline",
        "presentation_policy_context": "limites",
    }
    scope = PromptScope(mode=mode)
    text = _flat(render_scoped_prompt(scope, PromptCapability.OUTLINE, values).text)
    assert "vale a mais confiável" in text
    assert "Se o briefing começa por CORREÇÕES" in text
    assert "são o último recurso" in text or mode == "story"
    assert 'nunca "você vê"' in text
    assert "Nunca afirme as duas versões" in text
    assert "O title só promete o que os key_points" in text
    assert ("Uma sequência de datas não é uma história" in text) == (mode == "story")
    assert ("O mesmo acontecimento não ocupa dois slides" in text) == (mode == "story")


# Scenario: The mode decides the structure and the persona the voice
def test_the_cover_line_says_something() -> None:
    values: dict[str, object] = {
        "slide_number": 1,
        "title": TITLE,
        "key_points": POINT,
        "role": "hook",
        "hook_text": "De onde vinha a água?",
        "locale": "pt",
        "phase": "content",
        "presentation_policy_context": "limites",
        "persona_context": "Frases curtas.",
        "quality_rubric": "rubrica",
        "slide_limits": "heading: 64",
    }
    scope = PromptScope(mode="curiosities")
    text = _flat(render_scoped_prompt(scope, PromptCapability.CONTENT, values).text)
    assert "faz passar para o próximo slide" not in text
    assert "Nenhum suspense vazio" in text
    assert "Título e body falam da mesma coisa" in text


# Scenario: Every persona shares the added modes
@pytest.mark.parametrize("mode", ADDED)
def test_another_author_uses_the_files_of_the_mode(mode: str) -> None:
    project = CarouselProject(
        topic="Bolo de fubá",
        audience="a",
        niche="n",
        title="Bolo",
        content_mode=mode,
        author_identity={"name": "Lia", "handle": "@lia"},
    )
    assert project_prompts(project).other_author
    prompt = caption_prompt(
        project, CaptionSource(headings=[(1, "O bolo")], texts=("Misture.",))
    )
    assert prompt.trace["prompt_pack"] == PROMPT_PACK_PERSONAL_V1
    assert "Misture." in prompt.text
    older = PromptScope(other_author=True)
    assert older.prompt_files == PROMPT_PACK_AUTHOR


# Scenario: A correction of the research stands above the sources
@pytest.mark.parametrize("mode", ADDED)
def test_the_opening_lines_respect_the_corrections(mode: str) -> None:
    told = corrections_text({"corrections": ["O ano é 1750"]})
    values: dict[str, object] = {
        "topic": "t",
        "audience": "a",
        "brief": told,
        "sources": "s",
    }
    scope = PromptScope(mode=mode)
    text = _flat(render_scoped_prompt(scope, PromptCapability.HOOK, values).text)
    assert "O ano é 1750" in text
    assert "Se o briefing começa por CORREÇÕES" in text
