"""Which source texts can support a rule.

Gherkin: tests/features/educational_mode.feature
"""

from __future__ import annotations

import time

import pytest

from rag_backend.domain.citations import citable_ids

_LONG = 200_000


# Scenario: No sources to cite
@pytest.mark.parametrize(
    "text",
    [
        "",
        " . ",
        "https://gov.br/lei",
        "ftp://planalto.gov.br/a",
        "planalto.gov.br/lei.htm",
        "<https://x.com>, www.susep.gov.br.",
        "Fonte: https://x.com",
        "**Fonte:** https://x.com",
        "192.168.0.1/a",
        "localhost:80/a",
        "localhost.test:8080/a?b=c",
    ],
)
def test_addresses_alone_support_nothing(text: str) -> None:
    assert citable_ids([text]) == ()


# Scenario: No sources to cite
@pytest.mark.parametrize(
    "text",
    [
        "O prazo é de 30 dias.",
        "Fonte: a lei https://gov.br",
        "Leia gov.br/lei",
        "30%",
        "Lei: 15.040/2024",
        "Vigência: 11.12.2025",
        "SUSEP: 1.000",
        "Art.113",
        "Art.5º",
    ],
)
def test_any_text_beside_an_address_counts(text: str) -> None:
    assert citable_ids(["", text]) == ("S2",)


@pytest.mark.parametrize("piece", ["1.", "a-", "a.b/", "www."])
def test_long_unusual_text_is_read_quickly(piece: str) -> None:
    started = time.perf_counter()
    citable_ids([piece * (_LONG // len(piece))])
    assert time.perf_counter() - started < 1
