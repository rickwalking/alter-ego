"""The CTA copy never promises a weekday schedule (owner feedback, be190a0c)."""

from __future__ import annotations

import pytest

from rag_backend.modules.business_profile import deployed_profile

_CTA = deployed_profile().editorial.cta

_WEEKDAYS = (
    "segunda",
    "terça",
    "quarta",
    "quinta",
    "sexta",
    "sábado",
    "domingo",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


@pytest.mark.parametrize(
    "copy", [*_CTA.pt.model_dump().values(), *_CTA.en.model_dump().values()]
)
def test_no_cta_copy_names_a_weekday(copy: str) -> None:
    """Scenario: no CTA variant, PT or EN, mentions a day of the week."""
    lowered = copy.lower()
    assert not any(day in lowered for day in _WEEKDAYS), copy


def test_follow_cta_keeps_the_handle_and_the_promise() -> None:
    """Scenario: the follow CTA still names the handle and what the creator delivers."""
    pt = _CTA.pt.follow.format(handle="@pedromarins.ai")
    en = _CTA.en.follow.format(handle="@pedromarins.ai")
    assert pt == "Siga @pedromarins.ai: eu traduzo IA em decisões reais."
    assert en == "Follow @pedromarins.ai: I turn AI into real decisions."
