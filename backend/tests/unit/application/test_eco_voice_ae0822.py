"""What a slide of the echo design says aloud.

Gherkin: tests/features/eco_design_ae0822.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel_template.families.contract import (
    FamilySlide,
    Point,
    Quote,
    SlideKind,
)
from rag_backend.application.services.carousel_template.families.eco import ECO
from rag_backend.application.services.carousel_template.families.eco.hearing import (
    sentences,
)
from rag_backend.application.services.carousel_template.families.eco.quoting import (
    quoted,
)
from rag_backend.application.services.carousel_template.families.eco.voice import (
    echo_word,
    statement,
    struck_rule,
)
from rag_backend.application.services.carousel_template.families.kit import (
    bold_parts,
    plain_text,
)


def _slide(heading: str, body: str = "", language: str = "pt") -> FamilySlide:
    return FamilySlide(SlideKind.TEXT, heading=heading, body=body, language=language)


# Scenario: The word that echoes
@pytest.mark.parametrize(
    ("heading", "body", "language", "word"),
    [
        ("Dá pra trocar, sim", "A troca segue a lei.", "pt", "trocar"),
        ("O joelho reclama", "O joelho avisa cedo.", "pt", "joelho"),
        ("O índice pesa mais", "Um índice alto custa.", "pt", "índice"),
        ("Leia o contrato", "Os contratos mudaram.", "pt", "contrato"),
        ("Movimento é remédio", "O movimento certo nutre.", "pt", "Movimento"),
        ("O bolo e o forno", "O forno assa. O forno, o bolo.", "pt", "forno"),
        ("O bolo e o forno", "O forno assa. O **bolo** cresce.", "pt", "bolo"),
        ("O bolo e o forno", "O forno e o bolo.", "pt", "forno"),
        ("Check the batter", "The batter is thick.", "en", "batter"),
        ("Savings that grow", "Your savings grow daily.", "en", "grow"),
    ],
)
def test_the_word_said_again(heading: str, body: str, language: str, word: str) -> None:
    assert echo_word(_slide(heading, body, language)) == word


# Scenario: The word that echoes
def test_every_text_of_the_slide_is_heard() -> None:
    points = (Point("Um forno", "quente"),)
    listed = FamilySlide(SlideKind.POINTS, heading="Sobre o forno", points=points)
    said = FamilySlide(
        SlideKind.QUOTE, heading="Sobre o forno", quote=Quote("O forno decide")
    )
    extra = FamilySlide(SlideKind.COVER, heading="Sobre o forno", extra="Meu forno")
    assert [echo_word(each) for each in (listed, said, extra)] == ["forno"] * 3


# Scenario: Nothing echoes that would say something else alone
@pytest.mark.parametrize(
    ("heading", "body", "language"),
    [
        ("O forno não apaga erros", "O forno assa.", "pt"),
        ("Evite o forno", "O forno assa.", "pt"),
        ("O fim do contrato", "O contrato acabou.", "pt"),
        ("O forno decide", "Sem o forno quente, tudo muda.", "pt"),
        ("Fale com Maria Silva", "Maria Silva atende. A Silva sabe.", "pt"),
        ("Seguro e morte", "A morte muda planos.", "pt"),
        ("O que muda para quem compra", "Muda para todos.", "pt"),
        ("O forno decide", "A massa cresce.", "pt"),
        ("Uma fé só", "A fé move.", "pt"),
        ("A Lei 15.040/2024", "15.040/2024 vale.", "pt"),
        ("Troque agora o óleo", "A troca é simples.", "pt"),
        ("Contrato assinado", "Assinar é rápido.", "pt"),
        ("Don't trust the oven", "The oven lies.", "en"),
        ("The oven decides", "You can\u2019t rush the oven.", "en"),
        ("Without an oven", "The oven is optional.", "en"),
        ("", "", "pt"),
    ],
)
def test_no_word_echoes(heading: str, body: str, language: str) -> None:
    assert echo_word(_slide(heading, body, language)) == ""


# Scenario: Portuguese and English do not mix
def test_no_is_not_the_same_word_in_both_languages() -> None:
    heading, body = "Clima no quintal", "O quintal pede sol."
    assert echo_word(_slide(heading, body)) == "quintal"
    assert echo_word(_slide("No garden today", "A garden needs sun.", "en")) == ""


# Scenario: The statement in narrow letters
@pytest.mark.parametrize(
    ("body", "language", "words"),
    [
        ("Pode indicar **qualquer pessoa**. Um filho.", "pt", "qualquer pessoa"),
        ("Paga **pelo tempo restante**, e fim.", "pt", "pelo tempo restante"),
        ("Veja **3 passos** e o **contexto longo** ajuda.", "pt", "contexto longo"),
        ("You can name **any person** you like.", "en", "any person"),
        ("O **contexto longo.** Outro texto.", "pt", "contexto longo"),
    ],
)
def test_the_bold_phrase_is_the_statement(body: str, language: str, words: str) -> None:
    assert statement(_slide("Título", body, language)) == words


# Scenario: No statement that is only half of the truth
@pytest.mark.parametrize(
    ("body", "language"),
    [
        ("Não indique **qualquer pessoa**.", "pt"),
        ("Você **não precisa** pagar.", "pt"),
        ("Vale **para todos** se houver contrato.", "pt"),
        ("Pode ser **em vida** ou no testamento.", "pt"),
        ("Será **qualquer pessoa**?", "pt"),
        ("São **30 dias** de prazo.", "pt"),
        ("Um **super**mercado aberto.", "pt"),
        ("Isso é **uma frase longa demais para caber**.", "pt"),
        ("Fala **de um a um de** tudo.", "pt"),
        ("Cobre **morte natural** também.", "pt"),
        ("O **pão**.", "pt"),
        ("Sem negrito nenhum.", "pt"),
        ("It covers **any person** unless excluded.", "en"),
        ("It doesn't cover **any person** there.", "en"),
        ("", "en"),
    ],
)
def test_no_statement(body: str, language: str) -> None:
    assert statement(_slide("Título", body, language)) == ""


# Scenario: A rule that is over is struck out
@pytest.mark.parametrize(
    ("body", "language", "rule"),
    [
        (
            "A lei derruba os arts. 757 a 802 do Código Civil. Agora vale outra.",
            "pt",
            "arts. 757 a 802 do Código Civil",
        ),
        (
            "Tudo mudou. A resolução revogou a portaria 88 de 2009.",
            "pt",
            "portaria 88 de 2009",
        ),
        ("The bill passed. It repeals the Corn Act.", "en", "Corn Act"),
    ],
)
def test_the_rule_that_is_over(body: str, language: str, rule: str) -> None:
    assert struck_rule(_slide("Título", body, language)) == rule


# Scenario: What is still in force is never struck out
@pytest.mark.parametrize(
    ("body", "language"),
    [
        ("A lei não derruba os arts. 757 a 802.", "pt"),
        ("O projeto revoga a portaria 88 de 2009.", "pt"),
        ("A lei revoga parte da portaria 88 de 2009.", "pt"),
        ("A lei revoga a portaria 88 se for aprovada.", "pt"),
        ("A lei revoga a portaria 88 de 2009?", "pt"),
        ("A lei revoga a portaria 88, e mantém a 90.", "pt"),
        ("A lei revoga a portaria 88 e revoga a portaria 90.", "pt"),
        ("A lei derruba o preço do seguro.", "pt"),
        ("A portaria 88 de 2009 continua valendo.", "pt"),
        (f"A lei revoga a portaria {'muito ' * 9}longa.", "pt"),
        ("A lei revoga a lei.", "pt"),
        ("It would repeal the Corn Act.", "en"),
        ("The bill never repeals the Corn Act.", "en"),
        ("", "pt"),
    ],
)
def test_nothing_is_struck_out(body: str, language: str) -> None:
    assert struck_rule(_slide("Título", body, language)) == ""


# Scenario: A rule that is over is struck out
def test_a_shortened_word_does_not_end_a_sentence() -> None:
    text = "Veja o art. Segundo da lei. Depois assine! “Pronto.” Fim"
    assert sentences(text) == [
        "Veja o art. Segundo da lei.",
        "Depois assine!",
        "“Pronto.”",
        "Fim",
    ]


# Scenario: The statement in narrow letters
def test_bold_words_are_read_without_their_marks() -> None:
    assert bold_parts("Um **dois três** e <strong>quatro</strong> ** **") == (
        "dois três",
        "quatro",
    )
    assert plain_text("Um **dois** três") == "Um dois três"


# Scenario: Somebody else's words stand between quotation marks
@pytest.mark.parametrize(
    ("words", "drawn"),
    [
        ("Eu disse isso.", "\u201cEu disse isso.\u201d"),
        ("\u201cEu disse isso.\u201d", "\u201cEu disse isso.\u201d"),
        ('"Eu disse isso".', '"Eu disse isso".'),
        ("\u00abEu disse\u00bb", "\u00abEu disse\u00bb"),
        ('"Ele disse "sim" hoje"', '"Ele disse "sim" hoje"'),
        ('"Sim" ou "não"', '\u201c"Sim" ou "não"\u201d'),
        ('Ele disse "sim"', '\u201cEle disse "sim"\u201d'),
        ("\u201cEu disse", "\u201cEu disse\u201d"),
        ("Eu disse\u201d", "\u201cEu disse\u201d"),
        ("", ""),
    ],
)
def test_the_words_of_somebody_else_are_marked(words: str, drawn: str) -> None:
    assert quoted(words) == drawn


# Scenario: Somebody else's words stand between quotation marks
def test_the_quote_slide_shows_the_marks_once() -> None:
    given = {"pt": "A gente queria.", "en": "\u201cA gente queria.\u201d"}
    for language, words in given.items():
        slide = FamilySlide(
            SlideKind.QUOTE, quote=Quote(words, "Ana"), number=7, language=language
        )
        assert ">\u201cA gente queria.\u201d</p>" in ECO.draw(slide).markup
