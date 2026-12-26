"""The claim rules an insurer's carousel carries in its workflow state."""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.claims_policy import claim_rules_of
from rag_backend.modules.business_profile import deployed_profile
from tests.support.insurance_deployment import serve_insurance

LAW_WITHOUT_SOURCE = "A lei pede que você conte o que sabe."
LAW_WARNING = "claim_law_unsourced"


def insurer_state() -> dict[str, object]:
    """A state with the insurer's rules, leaving the served companies as they are."""
    with pytest.MonkeyPatch.context() as only_here:
        serve_insurance(only_here)
        return {"claim_rules": claim_rules_of(deployed_profile())}


def warnings_of(report: object) -> list[tuple[object, object]]:
    """The slide and severity of each law warning in a validation report."""
    assert isinstance(report, dict)
    return [
        (each["slide_index"], each["severity"])
        for each in report["violations"]
        if each["code"] == LAW_WARNING
    ]


__all__ = ["LAW_WARNING", "LAW_WITHOUT_SOURCE", "insurer_state", "warnings_of"]
