"""A try or a correction that changes a rule of the slide is not kept.

Gherkin: tests/features/company_voice_ae0807.feature
"""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from rag_backend.agents.prompts.pack_render import render_scoped
from rag_backend.application.services.carousel import slide_fix_loop
from rag_backend.application.services.carousel.low_voices import raise_low_voices
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.services.carousel.slide_fix_length import Rewritten
from rag_backend.application.services.carousel.slide_fix_loop import fix_slide
from rag_backend.application.services.carousel.slide_fix_types import (
    SlideFixTools,
    SlideTarget,
)
from rag_backend.application.services.carousel.slide_rules import record_rule_changes
from rag_backend.domain.constants.prompt_packs import PromptCapability
from tests.unit.application.test_company_voice_ae0807 import (
    _PACKS,
    _loop,
    _scope,
    _words,
)
from tests.unit.application.test_low_voices_ae0784 import _answer, _command, _Speaker
from tests.unit.application.test_points_in_voice_ae0790 import (
    _VOICE,
    _Judge,
    _Rewriter,
    _target,
)

pytestmark = pytest.mark.unit

_BAN = "Em 1912, a carência não pode ser convencionada na troca do contrato."
_CHECK = "Em 1912, confira se há carência na troca do contrato de seguro."
_SAME = "Em 1912, ninguém pode convencionar a carência na troca do contrato."
_BAN_EN = "In 1912, a waiting period cannot be agreed when the contract changes."
_CHECK_EN = "In 1912, check whether the new contract has a waiting period."
_POLICY = create_time_policy_version("story")
_POINT = {"title": "A carência na troca", "body": _BAN}


def _held() -> SlideTarget:
    target = _target(_VOICE)
    for key, body in (("presentation_pt", _BAN), ("presentation_en", _BAN_EN)):
        shown = target.record[key]
        assert isinstance(shown, dict)
        shown["body"] = body
    return target


def _said(**bodies: str) -> str:
    return json.dumps({each: {"body": body} for each, body in bodies.items()})


@pytest.mark.parametrize("pack", _PACKS)
async def test_a_try_that_softens_a_ban_is_not_kept(pack: str) -> None:
    """Scenario: A ban that became a check is refused"""
    speaker = _Speaker(_answer(_CHECK), _answer(_SAME))
    command = _command(speaker, prompts=_scope(pack), draft={"draft_text": _BAN})
    updates = await raise_low_voices(command)
    assert updates["slide_drafts"][1]["draft_text"] == _SAME
    assert speaker.asked[1].changes.lost == (f'"não pode" ({_BAN})',)
    assert json.loads(speaker.asked[1].tried)["body"] == _CHECK


async def test_a_try_that_softens_a_point_uses_up_the_tries() -> None:
    """Scenario: A ban that became a check is refused"""
    soft = [{"title": "A carência na troca", "body": _CHECK}]
    speaker = _Speaker(_answer("Chagas viu.", soft))
    draft = {"draft_text": "Chagas viu isso.", "summary_points": [_POINT]}
    command = _command(speaker, prompts=_scope(_PACKS[0]), draft=draft)
    assert await raise_low_voices(command) == {}
    assert len(speaker.asked) == 3


async def test_a_long_text_may_not_drop_a_rule() -> None:
    """Scenario: A softened or hardened rule is refused in both languages"""
    long = " ".join([_BAN] * 12)
    speaker = _Speaker(_answer(_CHECK))
    command = _command(
        speaker,
        prompts=_scope(_PACKS[0]),
        draft={"draft_text": long},
        policy_version=_POLICY,
    )
    assert await raise_low_voices(command) == {}
    assert speaker.asked[0].excess
    assert '"não pode"' in speaker.asked[1].changes.lost[0]


async def test_a_long_try_is_told_of_the_rule_it_lost() -> None:
    """Scenario: A ban that became a check is refused"""
    speaker = _Speaker(_answer(" ".join([_CHECK] * 12)))
    command = _command(
        speaker,
        prompts=_scope(_PACKS[0]),
        draft={"draft_text": _BAN},
        policy_version=_POLICY,
    )
    assert await raise_low_voices(command) == {}
    assert speaker.asked[1].excess
    assert '"não pode"' in speaker.asked[1].changes.lost[0]


async def test_the_personal_studio_does_not_compare_rules() -> None:
    """Scenario: Older packs do not compare rules"""
    speaker = _Speaker(_answer(_CHECK))
    updates = await raise_low_voices(_command(speaker, draft={"draft_text": _BAN}))
    assert updates["slide_drafts"][1]["draft_text"] == _CHECK


@pytest.mark.parametrize(
    ("soft", "word"),
    [(_said(pt=_CHECK), "não pode"), (_said(en=_CHECK_EN), "cannot")],
)
async def test_a_correction_that_softens_a_ban_is_refused(soft: str, word: str) -> None:
    """Scenario: The English text of a correction keeps its rules too"""
    rewriter = _Rewriter(soft)
    ctx = _loop(rewriter, tries=2)
    result = await fix_slide(_held(), ctx)
    assert not result.fixed
    assert [each.outcome for each in result.attempts] == ["changed_rules"] * 2
    assert isinstance(ctx.tools.scorer, _Judge)
    assert ctx.tools.scorer.texts == []
    told = json.dumps(f'The last attempt lost "{word}"', ensure_ascii=False)
    assert told.strip('"').replace("\\", "") in rewriter.prompts[1].replace("\\", "")


async def test_shortening_cannot_drop_a_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: Shortening a correction cannot drop a rule"""

    async def cut(said: Rewritten, _tools: SlideFixTools) -> dict[str, object]:
        shown = said.record["presentation_pt"]
        assert isinstance(shown, dict)
        return {**said.record, "presentation_pt": {**shown, "body": _CHECK}}

    monkeypatch.setattr(slide_fix_loop, "within_limits", cut)
    result = await fix_slide(_held(), _loop(_Rewriter(_said(pt=_SAME))))
    assert [each.outcome for each in result.attempts] == ["changed_rules"]


def test_a_missing_language_loses_its_rules() -> None:
    record = _held().record
    without = {key: value for key, value in record.items() if key != "presentation_en"}
    assert '"cannot"' in record_rule_changes(record, without).lost[0]
    assert not record_rule_changes(record, replace(_held()).record)


@pytest.mark.parametrize("pack", _PACKS)
def test_the_next_try_reads_what_went(pack: str) -> None:
    """Scenario: A ban that became a check is refused"""
    values = {
        "style_guide": "Frases curtas.",
        "title": "A troca",
        "facts": ("A troca não tem carência.",),
        "slide_json": "{}",
        "lost": (f'"não pode" ({_BAN})',),
        "added": ('"sempre" (Vale sempre.)',),
    }
    text = _words(
        render_scoped(_scope(pack), PromptCapability.VOICE_REWRITE, values).text
    )
    assert "uma palavra que faz a regra" in text
    assert "não pode" in text
    assert "Ela trouxe isto, que ninguém disse. Tire:" in text
