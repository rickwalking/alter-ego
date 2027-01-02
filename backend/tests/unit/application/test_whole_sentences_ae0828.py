"""A text is made to fit by whole sentences only.

Gherkin: tests/features/cover_text_whole_ae0828.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.whole_sentences import (
    stops_halfway,
    whole_sentences_within,
)

_COPILOT = "O Copilot escreve uma função em 10 segundos. Você leva uma manhã."


# Scenario: A text that is too long keeps its whole sentences
@pytest.mark.parametrize(
    ("text", "room", "kept"),
    [
        (_COPILOT, 65, _COPILOT),
        (_COPILOT, 64, "O Copilot escreve uma função em 10 segundos."),
        (_COPILOT, 44, "O Copilot escreve uma função em 10 segundos."),
        (_COPILOT, 43, ""),
        ("Uma frase sem fim que passa do espaço que ela tem", 20, ""),
        ("Mudou? Sim! E agora vem a parte longa da conversa.", 20, "Mudou? Sim!"),
        ("  Cabe.  ", 10, "Cabe."),
    ],
)
def test_only_whole_sentences_stay(text: str, room: int, kept: str) -> None:
    assert whole_sentences_within(text, room) == kept


# Scenario: A text that is too long keeps its whole sentences
@pytest.mark.parametrize(
    "text",
    [
        "Segundo o art. 5 da lei, a regra vale para todos.",
        "A Lei nº 15.040 mudou o prazo de todos os contratos.",
        "O Grok 3.5 responde mais rápido do que o anterior.",
        "O Node.js roda no servidor de quase todo mundo.",
        "Falei com o Dr. Silva sobre o contrato de ontem.",
        "See No. 5 on the list of the things that changed.",
        "Ele parou... E ninguém soube dizer qual foi o motivo.",
        "Ele parou… E ninguém soube dizer qual foi o motivo.",
        "A conta fecha em aprox. 10 dias para quem paga cedo.",
    ],
)
def test_a_point_inside_a_sentence_ends_nothing(text: str) -> None:
    assert whole_sentences_within(text, len(text) - 1) == ""


# Scenario: A text that is too long keeps its whole sentences
@pytest.mark.parametrize(
    ("text", "room", "kept"),
    [
        ("Eu disse que não. 20 pessoas ouviram isso.", 20, "Eu disse que não."),
        ("He said no. Then everyone went back home.", 15, "He said no."),
        ("**Pare agora.** Depois leia o resto dele.", 20, "**Pare agora.**"),
        (
            "<strong>Stop now.</strong> Then read all of it.",
            30,
            "<strong>Stop now.</strong>",
        ),
        ("**Pare agora. Depois leia** o resto dele.", 15, "**Pare agora.**"),
        ("**Pare agora. Depois leia** o resto dele.", 14, ""),
        (
            "<strong>Stop now. Then read</strong> all of it.",
            30,
            "<strong>Stop now.</strong>",
        ),
        ('Ele disse "pare." Depois foi embora de vez.', 20, 'Ele disse "pare."'),
    ],
)
def test_marks_around_a_sentence_stay_closed(text: str, room: int, kept: str) -> None:
    assert whole_sentences_within(text, room) == kept


# Scenario: A cover text that stops halfway is left out
@pytest.mark.parametrize(
    ("text", "halfway"),
    [
        ("O Copilot escreve uma função em 10…", True),
        ("O Copilot escreve uma função em 10...", True),
        ("Você leva uma manhã para entender, **mas…**", True),
        ("Três coisas mudaram:", True),
        ("E tem mais,", True),
        ("Você leva uma manhã", False),
        ("Você leva uma manhã.", False),
        ("", False),
    ],
)
def test_an_open_end_is_seen(text: str, halfway: bool) -> None:
    assert stops_halfway(text) is halfway
