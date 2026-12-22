"""Words a life insurance slide may not use, and references its source must hold.

Gherkin: tests/features/life_insurance_claims.feature
"""

from __future__ import annotations

import pytest

from rag_backend.domain.life_insurance_claims import (
    CLAIM_ADVICE,
    CLAIM_ARTICLE,
    CLAIM_COMPARISON,
    CLAIM_FORBIDDEN_PHRASE,
    CLAIM_GUARANTEE,
    CLAIM_PRICE,
    CLAIM_STATISTIC,
    CLAIM_TESTIMONIAL,
    CLAIM_URGENCY,
    SlideClaims,
    claim_findings,
)
from tests.support.etiqueta_deck import reference_slides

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
    assert _codes("O art. 113 diz isso.", source_id="") == [CLAIM_ARTICLE]
    assert _codes("O art. 113 diz isso.", source_id="S9") == [CLAIM_ARTICLE]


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
