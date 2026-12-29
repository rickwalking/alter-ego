"""Remarks about facts nobody knows."""

from __future__ import annotations

import pytest

from rag_backend.domain.unknown_facts import without_unknown_facts


# Scenario: Nothing is said about a date or an author nobody knows
@pytest.mark.parametrize(
    ("written", "expected"),
    [
        ("Droga Raia, sem data no material", "Droga Raia"),
        ("Droga Raia, no date in material", "Droga Raia"),
        ("Estudo (s.d.) mostra", "Estudo mostra"),
        ("Silva, s.d.", "Silva"),
        ("Silva, n.d.", "Silva"),
        ("Pesquisa, data não informada, mostra o risco", "Pesquisa mostra o risco"),
        ("Jornal, author unknown.", "Jornal."),
        ("Jornal, autor desconhecido, 2025", "Jornal, 2025"),
        ("Jornal, sem autor, sem data.", "Jornal."),
        ("Jornal (sem autor e sem data)", "Jornal"),
        ("OpenAI, undated, openai.com", "OpenAI, openai.com"),
        ("Taxa, with no date given. Next", "Taxa. Next"),
        ("Jornal \u2014 data de publicação não informada", "Jornal"),
        ("Estudo no Brasil, no date", "Estudo no Brasil"),
        ("Texto.\nFonte: não informada", "Texto.\n"),
        ("**Source:** unknown\nText", "Text"),
        ('{"body": "Jornal, sem data", "n": 1}', '{"body": "Jornal", "n": 1}'),
    ],
)
def test_the_remark_goes(written: str, expected: str) -> None:
    assert without_unknown_facts(written) == expected
    assert without_unknown_facts(expected) == expected


# Scenario: A sentence about a missing date is kept
@pytest.mark.parametrize(
    "written",
    [
        "Contrato sem data, leia antes",
        "Reunião sem pauta, sem data, sem dono",
        "Reunião sem pauta, sem data.",
        "No agenda, no date, no owner",
        "As sete não têm identificação ou data informada.",
        "The application date was not provided",
        "Corra, sem fonte de renda",
        "",
    ],
)
def test_prose_is_kept(written: str) -> None:
    assert without_unknown_facts(written) == written
