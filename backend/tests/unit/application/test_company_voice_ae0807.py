"""A company's slides reach the voice limit before the review.

Gherkin: tests/features/company_voice_ae0807.feature
"""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from rag_backend.agents.prompts.pack_manifest import PROMPTS_DIR, load_pack
from rag_backend.agents.prompts.pack_render import render_scoped
from rag_backend.application.services.carousel.low_voices import (
    VOICE_TRIES,
    raise_low_voices,
)
from rag_backend.application.services.carousel.outline_normalize import (
    normalize_editorial_outline,
)
from rag_backend.application.services.carousel.slide_fix_kept import (
    changed_text,
    held_by_voice,
)
from rag_backend.application.services.carousel.slide_fix_loop import (
    LoopContext,
    fix_slide,
)
from rag_backend.application.services.carousel.slide_fix_types import (
    SlideFixSettings,
    SlideIssue,
    SlideTarget,
)
from rag_backend.domain.claim_figures import unsupported_figures
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.models.prompt_scope import PackVoice, PromptScope
from rag_backend.modules.business_profile import deployed_profile, new_studio_key
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.insurance_deployment import serve_insurance
from tests.support.studio_company import ANSWERS
from tests.unit.application.test_low_voices_ae0784 import (
    FLAT,
    SAID,
    _answer,
    _command,
    _Speaker,
)
from tests.unit.application.test_points_in_voice_ae0790 import (
    _VOICE,
    _context,
    _Judge,
    _record,
    _Rewriter,
    _target,
)

pytestmark = pytest.mark.unit

_PACKS = ("business/v6", "studio/v2", "studio/v3")
_BEFORE = {
    "business/v6": "business/v5",
    "studio/v2": "studio/v1",
    "studio/v3": "studio/v1",
}
_READ_BY_THE_JUDGE = (
    PromptCapability.PERSONA_ENFORCE,
    PromptCapability.PERSONA_EVALUATE,
)


def _scope(pack: str) -> PromptScope:
    return PromptScope(
        pack=pack, mode="educational", voice=PackVoice(profile_name="Mercado Aurora")
    )


def _words(text: str) -> str:
    return " ".join(text.split())


def _loop(rewriter: _Rewriter, *, pack: str = _PACKS[0], tries: int = 1) -> LoopContext:
    ctx = _context(rewriter, _Judge())
    return replace(
        ctx,
        tools=replace(ctx.tools, prompts=_scope(pack)),
        settings=SlideFixSettings(attempts=tries, escalation_attempts=0),
    )


@pytest.mark.parametrize("pack", _PACKS)
async def test_a_low_slide_of_a_company_is_said_again(pack: str) -> None:
    """Scenario: A low slide of a company with a file is said again"""
    speaker = _Speaker(_answer())
    updates = await raise_low_voices(_command(speaker, prompts=_scope(pack)))
    assert len(speaker.asked) == 1
    assert updates["slide_drafts"][1]["draft_text"] == SAID
    assert updates["persona_scores"]["slide_2"] == {"overall": 83.0}


async def test_no_more_than_three_tries() -> None:
    """Scenario: The tries of a company have a limit"""
    speaker = _Speaker(_answer())
    command = _command(speaker, prompts=_scope(_PACKS[0]), new={"overall": 41.0})
    assert await raise_low_voices(command) == {}
    assert len(speaker.asked) == VOICE_TRIES == 3


async def test_a_try_with_another_number_is_not_kept() -> None:
    """Scenario: A try never changes a fact of a company"""
    speaker = _Speaker(_answer(SAID.replace("1912", "1913")))
    command = _command(speaker, prompts=_scope(_PACKS[0]))
    assert await raise_low_voices(command) == {}
    assert command.updates["slide_drafts"][1]["draft_text"] == FLAT


def test_the_try_of_a_company_with_a_file_knows_its_rules() -> None:
    """Scenario: The try knows the rules of a company"""
    values = {
        "style_guide": "Frases curtas.",
        "title": "A troca pede a nota",
        "facts": ("A nota prova a compra.",),
        "slide_json": "{}",
    }
    scope = _scope(_PACKS[0])
    text = _words(render_scoped(scope, PromptCapability.VOICE_REWRITE, values).text)
    assert "Cada condição, exceção e prazo do texto de hoje continua inteiro" in text
    assert "Uma proibição continua proibição" in text
    assert 'sem "eu", sem elogio, sem promessa, sem recomendar produto' in text


@pytest.mark.parametrize("pack", _PACKS)
@pytest.mark.parametrize("last", ["save", "recap"])
def test_the_plan_asks_for_plain_titles(pack: str, last: str) -> None:
    """Scenario: The plan asks for titles in everyday words"""
    roles = ("hook", "overview", "rule", "twist", last, "cta")
    values = {
        "topic": "Troca de produto",
        "audience": "Clientes",
        "roles": roles,
        "slide_count": len(roles),
        "locale": "pt",
        "phase": "outline",
        "presentation_policy_context": "contrato",
    }
    text = _words(render_scoped(_scope(pack), PromptCapability.OUTLINE, values).text)
    assert "Escreva cada title como alguém diria a quem perguntou" in text
    assert "Title simples não perde exatidão" in text
    assert "Se a fonte tem uma condição ou exceção, ela aparece no slide" in text
    assert "source_id" in text


@pytest.mark.parametrize("pack", _PACKS)
async def test_a_correction_makes_no_statement_of_its_own(pack: str) -> None:
    """Scenario: A correction makes no statement of its own"""
    rewriter = _Rewriter("no json")
    await fix_slide(_target(_VOICE), _loop(rewriter, pack=pack))
    text = _words(rewriter.prompts[0])
    assert "keeping its meaning and its role" in text
    assert (
        "stays an order to the reader, in the heading, the body and the items" in text
    )
    assert "state nothing that the current copy" in text
    assert "A legal or contract term is never swapped for another" in text
    assert "Who does not say something stays the same" in text
    assert "Write statements" not in text


@pytest.mark.parametrize("pack", _PACKS)
def test_the_correction_of_the_older_packs_is_the_one_they_had(pack: str) -> None:
    """Scenario: The correction of a carousel that exists stays as it was"""
    asked = PromptCapability.SLIDE_FIX
    now = load_pack(pack).find(asked, "educational")
    before = load_pack(_BEFORE[pack]).find(asked, "educational")
    assert before is not None
    assert now != before
    template = (
        PROMPTS_DIR / before.domain / before.version / "slide_fix.yaml"
    ).read_text()
    assert "Write statements." in template


@pytest.mark.parametrize("pack", _PACKS)
def test_a_try_makes_no_statement_of_its_own(pack: str) -> None:
    """Scenario: A try makes no statement of its own"""
    values = {
        "style_guide": "Frases curtas.",
        "title": "A troca pede a nota",
        "facts": ("A nota prova a compra.",),
        "slide_json": "{}",
    }
    scope = _scope(pack)
    text = _words(render_scoped(scope, PromptCapability.VOICE_REWRITE, values).text)
    assert "continua uma ordem a quem lê, no title e no body" in text
    assert "não afirma nada que o plano ou o texto de hoje não digam" in text
    assert '"ajuda a escolher" nunca vira "define a escolha"' in text


def test_new_carousels_get_the_new_packs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: New carousels of every company use the new texts"""
    serve_insurance(monkeypatch)
    made = studio_profile(new_studio_key(), StudioAnswers.model_validate(ANSWERS))
    assert deployed_profile().editorial.prompt_pack == "business/v6"
    assert made.editorial.prompt_pack == "studio/v3"


@pytest.mark.parametrize("pack", ["business/v5", "business/v3"])
async def test_an_older_carousel_is_as_before(pack: str) -> None:
    """Scenario: Existing carousels do not change"""
    scope = _scope(pack)
    assert scope.prompt_files == pack
    assert not held_by_voice(_target(_VOICE), scope)
    speaker = _Speaker(_answer())
    assert await raise_low_voices(_command(speaker, prompts=scope)) == {}
    assert speaker.asked == []


@pytest.mark.parametrize("pack", _PACKS)
@pytest.mark.parametrize("capability", _READ_BY_THE_JUDGE)
def test_the_judge_reads_the_same_files(
    pack: str, capability: PromptCapability
) -> None:
    """Scenario: The judge reads what it read before"""
    now = load_pack(pack).find(capability, "educational")
    assert now == load_pack(_BEFORE[pack]).find(capability, "educational")


async def test_a_correction_that_loses_a_number_is_refused() -> None:
    """Scenario: A corrected slide keeps its facts"""
    target = _target(_VOICE)
    record = target.record["presentation_pt"]
    assert isinstance(record, dict)
    record["body"] = "Em 1912, Belisário Pena fez 3 viagens."
    lost = {"pt": {"body": "Gente, fogo alto: Belisário Pena fez viagens em 1912."}}
    rewriter = _Rewriter(json.dumps(lost, ensure_ascii=False))
    ctx = _loop(rewriter, tries=2)
    result = await fix_slide(target, ctx)
    assert not result.fixed
    assert [each.outcome for each in result.attempts] == ["changed_facts"] * 2
    assert isinstance(ctx.tools.scorer, _Judge)
    assert ctx.tools.scorer.texts == []
    assert "The last attempt lost 3, which must stay" in rewriter.prompts[1]


def test_a_name_nobody_gave_is_told() -> None:
    """Scenario: A corrected slide keeps its facts"""
    target = replace(_target(_VOICE), source="A regra vale em Recife.")
    said = _record()
    shown = said["presentation_pt"]
    assert isinstance(shown, dict)
    said["presentation_pt"] = {
        **shown,
        "body": f"{shown['body']} Vale em Recife e em Manaus.",
    }
    refusal = changed_text(target, said, {})
    assert refusal is not None
    assert refusal[0] == "changed_facts"
    assert refusal[1].message == "The last attempt added Manaus, which nobody gave"
    assert changed_text(target, target.record, {}) is None


def test_a_slide_without_a_fault_is_not_held_by_its_voice() -> None:
    target = SlideTarget(slide_index=2, record={}, issues=())
    pending = replace(target, issues=(SlideIssue(code="body_too_long", message="m"),))
    assert not held_by_voice(target, _scope(_PACKS[0]))
    assert not held_by_voice(pending, _scope(_PACKS[0]))


@pytest.mark.parametrize(
    ("point", "kept"),
    [
        (
            {"title": "Peça a nota", "body": "Ela prova a compra."},
            "Peça a nota: Ela prova a compra.",
        ),
        ({"title": "Peça a nota"}, "Peça a nota"),
        ({"pt": "Peça a nota", "en": "Ask"}, "Peça a nota"),
        ("Peça a nota", "Peça a nota"),
    ],
)
def test_a_planned_point_keeps_its_title_and_text(point: object, kept: str) -> None:
    """Scenario: Planned points with a title and a text are kept"""
    (slide,) = normalize_editorial_outline([{"title": "T", "key_points": [point, {}]}])
    assert slide["key_points"] == [kept]


@pytest.mark.parametrize(
    ("text", "refused"),
    [
        ("O prazo é de 1 ano.", []),
        ("O prazo é de um ano.", []),
        ("The deadline is 1 year.", []),
        ("The policyholder has one year.", []),
        ("O prazo é de 2 anos.", ["2 anos"]),
        ("The deadline is 1 month.", ["1 month"]),
    ],
)
def test_one_year_is_found_in_the_law(text: str, refused: list[str]) -> None:
    """Scenario: A deadline of one year is found in the law"""
    law = "Prescrevem: II - em 1 (um) ano, contado da recusa; III - em 3 (três) anos."
    assert unsupported_figures(text, law) == refused
