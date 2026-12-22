"""Generic wording found by rules.

Gherkin: tests/features/slop_gate.feature
"""

from __future__ import annotations

import pytest

from rag_backend.domain.slop_copy import (
    SlopFinding,
    is_off_topic,
    is_stock_heading,
    slop_in_text,
    subject_stems,
)

_CLICHES = ["proteja quem você ama", "sem burocracia"]
_SUBJECT = subject_stems(["Quem recebe o seguro de vida", "Lei do contrato de seguro"])


# Scenario: Sector cliché
@pytest.mark.parametrize(
    "text",
    [
        "Proteja quem você ama",
        "PROTEJA QUEM VOCE AMA!",
        "Hoje, proteja <strong>quem você</strong> ama.",
        "Proteja **quem** você\nama",
    ],
)
def test_a_banned_phrase_is_quoted(text: str) -> None:
    assert slop_in_text(text, _CLICHES) == [
        SlopFinding("slop_cliche", "proteja quem você ama")
    ]


# Scenario: Every copy rule fires
@pytest.mark.parametrize(
    ("code", "text"),
    [
        ("slop_stock_phrase", "Nos dias de hoje, a apólice é digital."),
        ("slop_stock_phrase", "In today\u2019s world, policies are digital."),
        ("slop_stock_phrase", "Let's dive in."),
        ("slop_contrast", "Não é só um papel, é uma decisão."),
        ("slop_contrast", "A apólice não é apenas um contrato. É um cuidado."),
        ("slop_contrast", "Não se trata de só pagar: trata-se de escolher."),
        ("slop_contrast", "Isso não é somente seu \u2014 mas de todos."),
        ("slop_contrast", "It's not just a policy, it's a promise."),
        ("slop_contrast", "This isn\u2019t only paper. This is your name."),
        ("slop_contrast", "It is not merely a form; but a choice."),
        ("slop_contrast", "Não se trata apenas de dinheiro, e sim de cuidado."),
        ("slop_contrast", "Not just a contract \u2014 a commitment."),
        ("slop_triad", "Simples. Rápido. Seguro."),
        ("slop_triad", "Leia a apólice. Simples. Rápido. Seguro"),
        ("slop_triad", "Clear! Fast! Fair!"),
    ],
)
def test_generic_wording_is_found(code: str, text: str) -> None:
    [finding] = slop_in_text(text)
    assert finding.code == code
    assert finding.excerpt


# Scenario: Ordinary wording is left alone
@pytest.mark.parametrize(
    "text",
    [
        "",
        "Sem burocracias",
        "Não é herança. É um direito de quem está na apólice.",
        "Não é só o filho que pode receber.",
        "Não é só o cônjuge que recebe, e a lei explica por quê.",
        "Cônjuge, filho, mãe, amigo.",
        "Simples. Rápido.",
        "Leia. Confira. Guarde a confirmação.",
        "Prazo de 30 dias. Art. 86. Lei 15.040.",
        "Do not just sign it.",
        "Você pode indicar não só filhos, mas também amigos.",
        "Not just anyone can ask, so bring your ID.",
        "Not just parents: single people name someone too.",
        "Do not simply trust the brochure. It is a summary.",
        "Not only the spouse can receive.",
    ],
)
def test_ordinary_wording_passes(text: str) -> None:
    assert slop_in_text(text, _CLICHES) == []


# Scenario: Every copy rule fires
@pytest.mark.parametrize(
    "heading",
    [
        "O segredo que ninguém conta",
        "**Simples** assim.",
        "E agora?",
        "Don\u2019t wait!",
        "What you need to know",
    ],
)
def test_a_known_empty_heading_is_found(heading: str) -> None:
    assert is_stock_heading(heading)


# Scenario: Ordinary wording is left alone
@pytest.mark.parametrize(
    "heading",
    ["", "Peça por e-mail", "O RH pode ajudar", "E agora, quem recebe?"],
)
def test_a_specific_heading_is_not_a_known_empty_one(heading: str) -> None:
    assert not is_stock_heading(heading)


# Scenario: A heading without a word of the subject
@pytest.mark.parametrize(
    "heading",
    ["Um passo de cada vez", "O que muda para você", "E agora?", "Planeje o amanhã"],
)
def test_a_heading_without_the_subject_is_off_topic(heading: str) -> None:
    assert is_off_topic(heading, _SUBJECT)


# Scenario: Ordinary wording is left alone
@pytest.mark.parametrize(
    "heading", ["Você escolhe quem recebe", "Seguros e contratos", "", "  "]
)
def test_a_heading_about_the_subject_passes(heading: str) -> None:
    assert not is_off_topic(heading, _SUBJECT)


def test_nothing_is_generic_without_a_subject() -> None:
    assert not is_off_topic("E agora?", subject_stems(["para", "uma vez"]))
