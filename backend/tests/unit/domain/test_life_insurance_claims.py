"""Words a life insurance slide may not use, and references its source must hold.

Gherkin: tests/features/life_insurance_claims.feature
"""

from __future__ import annotations

import time

import pytest

from rag_backend.domain.claim_patterns import (
    CLAIM_ADVICE,
    CLAIM_COMPARISON,
    CLAIM_GUARANTEE,
    CLAIM_PRICE,
    CLAIM_TESTIMONIAL,
    CLAIM_URGENCY,
)
from rag_backend.domain.life_insurance_claims import (
    CLAIM_ARTICLE,
    CLAIM_FORBIDDEN_PHRASE,
    CLAIM_STATISTIC,
    SlideClaims,
    cited_passage,
    claim_findings,
)
from rag_backend.modules.business_profile.infrastructure.source_texts import (
    shipped_parts,
)
from tests.support.etiqueta_deck import reference_slides
from tests.unit.domain.claim_sentences import ALLOWED, REFUSED

_LAW = (
    "LEI Nº 15.040, DE 9 DE DEZEMBRO DE 2024. Art. 1º Pelo contrato de seguro. "
    "Art. 113. É livre a indicação. Art. 114. Art. 115. Art. 116. Art. 122. "
    "O prazo é de 30 dias e a multa é de 2%."
)
_SOURCES = {"S1": _LAW}


def _codes(text: str, label: str = "", source_id: str = "S1") -> list[str]:
    slide = SlideClaims((text,), label, source_id)
    return [each.code for each in claim_findings(slide, _SOURCES)]


# Scenario: Guaranteed payment
@pytest.mark.parametrize(
    "text",
    [
        "A seguradora paga todos os sinistros.",
        "O pagamento é garantido.",
        "O seguro cobre tudo.",
        "Ela <strong>nunca nega</strong> um pedido.",
        "O capital sempre é pago.",
        "The insurer pays every claim.",
        "Payment is guaranteed.",
        "It covers everything.",
    ],
)
def test_a_promise_of_payment_is_named(text: str) -> None:
    assert _codes(text) == [CLAIM_GUARANTEE]


# Scenario: Sales talk
@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Por R$ 30 ao mês.", CLAIM_PRICE),
        ("O seguro mais barato.", CLAIM_PRICE),
        ("Contrate já.", CLAIM_URGENCY),
        ("Buy now.", CLAIM_URGENCY),
        ("A melhor seguradora do país.", CLAIM_COMPARISON),
        ("The best life insurance.", CLAIM_COMPARISON),
        ("Você não paga imposto.", CLAIM_ADVICE),
        ("The money is tax-free.", CLAIM_ADVICE),
    ],
)
def test_sales_talk_is_named(text: str, code: str) -> None:
    assert _codes(text) == [code]


# Scenario: Sales talk
def test_the_profiles_forbidden_phrases_are_named_in_any_case() -> None:
    slide = SlideClaims(("PROTEJA quem você  ama.",))
    found = claim_findings(slide, {}, ["proteja quem você ama"])
    assert [(each.code, each.excerpt) for each in found] == [
        (CLAIM_FORBIDDEN_PHRASE, "proteja quem você ama")
    ]


# Scenario: Invented testimonial
@pytest.mark.parametrize(
    "text",
    [
        "Uma cliente perdeu o marido.",
        "Nosso segurado agradeceu.",
        "Leia o depoimento da Ana.",
        "Our client got the money.",
    ],
)
def test_a_customer_story_is_named(text: str) -> None:
    assert _codes(text) == [CLAIM_TESTIMONIAL]


# Scenario: Wrong article
@pytest.mark.parametrize(
    ("label", "missing"),
    [
        ("Lei 15.040/2024, arts. 113 e 114", []),
        ("Lei 15.040/2024, art. 1", []),
        ("Lei 15.040/2024, art. 13", ["art. 13"]),
        ("Lei 15.040/2024, arts. 113, 114 e 999", ["art. 999"]),
        ("Lei 10.406/2002, art. 113", ["10.406/2002"]),
    ],
)
def test_a_reference_must_be_in_the_stored_source(
    label: str, missing: list[str]
) -> None:
    found = claim_findings(SlideClaims((), label, "S1"), _SOURCES)
    assert [each.excerpt for each in found] == missing
    assert {each.code for each in found} <= {CLAIM_ARTICLE}


# Scenario: Wrong article
def test_a_slide_without_a_source_cannot_name_an_article() -> None:
    assert _codes("O art. 999 diz isso.", source_id="") == [CLAIM_ARTICLE]
    assert _codes("O art. 113 diz isso.", source_id="") == []
    assert _codes("", "Lei 15.040/2024, art. 113", "S9") == [CLAIM_ARTICLE] * 2


# Scenario: A figure without a source
@pytest.mark.parametrize(
    ("text", "codes"),
    [
        ("A multa é de 2%.", []),
        ("7 em cada 10 famílias não sabem.", [CLAIM_STATISTIC]),
        ("90% das apólices.", [CLAIM_STATISTIC]),
        ("3 milhões de pessoas.", [CLAIM_STATISTIC]),
        ("O prazo é de 30 dias.", []),
    ],
)
def test_a_figure_must_be_in_the_source(text: str, codes: list[str]) -> None:
    assert _codes(text) == codes


@pytest.mark.parametrize(
    "text",
    [
        "O seguro não garante o pagamento em todos os casos.",
        "Payment is not guaranteed.",
        "Confira se a sua apólice cobre invalidez.",
        "A seguradora pode negar o pedido.",
        "Quem não deixa beneficiário segue a lei.",
    ],
)
def test_plain_explanations_pass(text: str) -> None:
    assert _codes(text) == []


# Scenario: The reference deck
def test_the_reference_deck_breaks_no_rule() -> None:
    for slide in reference_slides():
        points = slide.summary_points or []
        texts = [slide.heading, slide.body]
        texts += [value for item in points for value in (item["title"], item["body"])]
        for label in (slide.visual or {}).get("labels", []):
            texts += label.values()
        cited = slide.citation or {}
        claims = SlideClaims(
            tuple(texts), cited.get("label", ""), cited.get("source_id", "")
        )
        assert claim_findings(claims, _SOURCES) == [], slide.heading


_LAW_URL = "https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2024/lei/L15040.htm"
_SHIPPED = {
    f"S{number}": part.text for number, part in enumerate(shipped_parts(_LAW_URL), 1)
}


# Scenario: Sales talk
@pytest.mark.parametrize("text", REFUSED)
def test_refused_sentences(text: str) -> None:
    assert claim_findings(SlideClaims((text,), "", "S1"), _SHIPPED)


# Scenario: Correct explanations
@pytest.mark.parametrize(("text", "source_id"), ALLOWED)
def test_allowed_sentences(text: str, source_id: str) -> None:
    assert claim_findings(SlideClaims((text,), "", source_id), _SHIPPED) == []


# Scenario: Correct explanations
def test_the_law_may_be_quoted() -> None:
    lines = [
        (source_id, line)
        for source_id, text in _SHIPPED.items()
        for line in text.splitlines()[1:]
    ]
    assert len(lines) > 100
    for source_id, line in lines:
        assert claim_findings(SlideClaims((line,), "", source_id), _SHIPPED) == [], line


# Scenario: A wrong deadline
@pytest.mark.parametrize(
    ("text", "wrong"),
    [
        ("A seguradora tem 10 dias para pagar.", ["10 dias"]),
        ("A seguradora tem trinta dias para pagar.", []),
        ("The insurer has 30 days to pay.", []),
        ("The insurer has sixty days to pay.", ["60 days"]),
        ("Ela tem 40 anos e contratou há 10 anos.", []),
    ],
)
def test_a_deadline_must_be_in_the_cited_article(text: str, wrong: list[str]) -> None:
    slide = SlideClaims((text,), "Lei 15.040/2024, art. 87", "S5")
    assert [each.excerpt for each in claim_findings(slide, _SHIPPED)] == wrong


# Scenario: Wrong article
@pytest.mark.parametrize(
    ("label", "source_id"),
    [
        ("Código Civil, art. 116", "S1"),
        ("Lei 10.406/2002, art. 113", "S1"),
        ("CC, art. 116", "S1"),
    ],
)
def test_another_law_is_not_this_one(label: str, source_id: str) -> None:
    assert claim_findings(SlideClaims((), label, source_id), _SHIPPED)


_CONSUMER_CODE = "Presidência da República\nLEI Nº 8.078, DE 1990\nArt. 46. Texto."


# Scenario: Wrong article
@pytest.mark.parametrize(
    ("label", "source"),
    [
        ("Lei 8.078/1990, art. 46", _CONSUMER_CODE),
        ("CDC, art. 46", _CONSUMER_CODE),
        ("Código de Defesa do Consumidor, art. 46", _CONSUMER_CODE),
        ("Código Civil, art. 757", "Art. 757. Texto colado sem o título."),
        ("Código dos Seguros, art. 113", _SHIPPED["S1"]),
    ],
)
def test_the_right_law_is_accepted_however_it_is_named(label: str, source: str) -> None:
    assert claim_findings(SlideClaims((), label, "S1"), {"S1": source}) == []


@pytest.mark.parametrize("piece", ["9", "1% ", "cobre tudo "])
def test_a_very_long_text_is_read_quickly(piece: str) -> None:
    started = time.perf_counter()
    claim_findings(SlideClaims((piece * (40_000 // len(piece)),)), _SHIPPED)
    assert time.perf_counter() - started < 2


# Scenario: Wrong article
def test_a_mention_inside_another_article_is_not_the_article() -> None:
    slide = SlideClaims((), "Lei 15.040/2024, art. 10", "S4")
    assert [each.code for each in claim_findings(slide, _SHIPPED)] == [CLAIM_ARTICLE]


def test_the_judge_reads_the_three_deadline_articles_whole() -> None:
    passage = cited_passage("Lei 15.040/2024, arts. 86, 87 e 88", _SHIPPED["S5"])
    assert passage.endswith("conforme disposto nos arts. 86 e 87 desta Lei.")
