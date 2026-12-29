"""Filled items are shortened by the model, not cut in the middle of a phrase.

Gherkin: tests/features/whole_filled_items_ae0785.feature
"""

from __future__ import annotations

from typing import cast

import pytest

from rag_backend.application.services.carousel.content_gate_repair import (
    GateRepairCommand,
    GateRepairOutcome,
    run_gate_repair,
)
from rag_backend.application.services.carousel.owner_autofix_fill import cut_text
from rag_backend.application.services.carousel.structure_fill import SlideOutline
from rag_backend.domain.constants.carousel import (
    SLIDE_TYPE_CONTENT,
    SLIDE_TYPE_SUMMARY,
)
from tests.unit.application.content_gate_repair_fixtures_ae0430 import (
    POLICY_V4,
    FakeRepairer,
)

_SUMMARY = 5
_LONG_TITLE = (
    "O acesso remoto entra nas novas regras de exportação para todos os clientes"
)
_LONG_BODY = (
    "A regra passa a valer para quem usa a máquina de longe em centros de dados "
    "fora do país e pede uma licença nova"
)
_ITEMS = 3
_TITLE_LIMIT = 36
_LONG_HEADING = "Um título do autor que passa muito do limite permitido " * 3


def _slide() -> dict[str, object]:
    base = {"slide_type": SLIDE_TYPE_SUMMARY, "body": ""}
    return {
        "slide_index": _SUMMARY,
        "slide_type": SLIDE_TYPE_SUMMARY,
        "presentation_pt": {**base, "heading": "O que fica"},
        "presentation_en": {**base, "heading": "What stays"},
    }


def _outline() -> dict[int, SlideOutline]:
    return {
        index: SlideOutline(
            title=_LONG_TITLE, key_points=(_LONG_BODY,), slide_type=SLIDE_TYPE_CONTENT
        )
        for index in range(1, _ITEMS + 1)
    }


def _answers(locale: str, title: str, body: str) -> dict[str, str]:
    path = f"{_SUMMARY}:{locale}:summary_points"
    return {
        f"{path}[{n}].{key}": text
        for n in range(_ITEMS)
        for key, text in (("title", title), ("body", body))
    }


async def _repair(
    repairer: FakeRepairer, slide: dict[str, object] | None = None
) -> GateRepairOutcome:
    return await run_gate_repair(
        GateRepairCommand(
            slides=[slide or _slide()],
            repairer=repairer,
            policy_version=POLICY_V4,
            outline=_outline(),
        )
    )


def _payload(outcome: GateRepairOutcome, locale: str) -> dict[str, object]:
    return cast(dict[str, object], outcome.slides[0][f"presentation_{locale}"])


def _points(outcome: GateRepairOutcome, locale: str) -> list[dict[str, str]]:
    return cast(list[dict[str, str]], _payload(outcome, locale)["summary_points"])


_PT = _answers("pt", "O acesso remoto entra na regra", "A licença vale de longe.")
_EN = _answers("en", "Remote access is covered", "The license covers remote use.")


@pytest.mark.unit
class TestModelShortens:
    async def test_the_whole_text_is_sent_with_its_limit(self) -> None:
        """Scenario: The model shortens a filled item that is too long"""
        repairer = FakeRepairer({**_PT, **_EN})
        outcome = await _repair(repairer)
        asked = {t.target_id: t for t in repairer.requests[0].targets}
        title = asked[f"{_SUMMARY}:pt:summary_points[0].title"]
        assert title.text == _LONG_TITLE
        assert title.max_characters is not None
        assert len(_LONG_TITLE) > title.max_characters
        assert _points(outcome, "pt")[0]["title"] == "O acesso remoto entra na regra"
        assert _points(outcome, "en")[0]["body"] == "The license covers remote use."
        too_long = [v for v in outcome.report.violations if v.code.endswith("too_long")]
        assert not too_long

    async def test_a_portuguese_copy_does_not_stay_in_english(self) -> None:
        """Scenario: The English copy of a shortened item was never translated"""
        outcome = await _repair(FakeRepairer(dict(_PT)))
        assert len(_points(outcome, "pt")) == _ITEMS
        assert "summary_points" not in _payload(outcome, "en")


@pytest.mark.unit
class TestNobodyShortens:
    async def test_filled_items_are_cut_and_written_texts_are_not(self) -> None:
        """Scenario: Nobody shortens a filled item"""
        slide = _slide()
        cast(dict[str, object], slide["presentation_pt"])["heading"] = _LONG_HEADING
        outcome = await _repair(FakeRepairer(fail=True), slide)
        title = _points(outcome, "pt")[0]["title"]
        assert len(title) < len(_LONG_TITLE)
        assert _LONG_TITLE.startswith(title)
        assert _payload(outcome, "pt")["heading"] == _LONG_HEADING
        assert outcome.report.blocking


@pytest.mark.unit
class TestCut:
    def test_a_sentence_that_fits_is_kept_whole(self) -> None:
        """Scenario: A long text is cut at the end of a sentence"""
        text = "A licença cobre o uso remoto. Ela começa a valer em janeiro."
        assert cut_text(text, _TITLE_LIMIT) == "A licença cobre o uso remoto."

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            (_LONG_TITLE, "O acesso remoto entra nas novas"),
            (
                "1. Reveja o contrato antes de assinar hoje",
                "1. Reveja o contrato antes",
            ),
        ],
    )
    def test_else_it_ends_at_a_word(self, text: str, expected: str) -> None:
        """Scenario: No sentence fits"""
        assert cut_text(text, _TITLE_LIMIT) == expected
