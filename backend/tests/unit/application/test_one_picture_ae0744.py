"""A note names slides to change and slides to leave alone.

Gherkin: tests/features/one_picture_ae0744.feature
"""

from __future__ import annotations

import pytest

from rag_backend.application.services.carousel.named_slides import read_named_slides
from rag_backend.application.services.carousel.revision_scope import revision_scope

pytestmark = pytest.mark.unit

ONLY_SEVEN = (
    "Davi, só o slide 7: quero uma pessoa jogando um arquivo no lixo, em vez da "
    "página. As outras imagens estão ótimas, não mexa nelas."
)


# Scenario: Slides to leave alone are left alone
@pytest.mark.parametrize(
    ("note", "wanted", "kept"),
    [
        (ONLY_SEVEN, {7}, set()),
        ("Slides 1, 5 e 8. Não mexa nos slides 2, 3 e 4", {1, 5, 8}, {2, 3, 4}),
        ("slides 2 e 3 não mexa", set(), {2, 3}),
        ("slide 7, não mexa nos outros", {7}, set()),
        ("mude o slide 7, não mexa no título", {7}, set()),
        ("não mude o texto do slide 7, só a imagem", {7}, set()),
        ("mude a imagem 3 sem mudar a imagem 4", {3}, {4}),
        ("mantenha o slide 3 como está", set(), {3}),
        ("mantenha o slide 3 mais curto", {3}, set()),
        ("As imagens 2 e 3 estão boas, não mexa nelas", set(), {2, 3}),
        ("O slide 7 está bom, mas falta uma pessoa", {7}, set()),
        ("Keep the tone, but change slide 3", {3}, set()),
        ("Don't touch slides 1-3; redo image 4", {4}, {1, 2, 3}),
        ("não mexa em nada, só no slide n. 5", {5}, set()),
        ("Slide 2 mais curto. Não mexa no slide 2 em inglês", {2}, set()),
        ("Slide 99: apague. Slide 2: deixe como está.", {99}, {2}),
        ("Slide 2: deixe como está, slide 3: mais curto", {3}, {2}),
        ("Slide 2: mantenha e o slide 3 mais curto", {3}, {2}),
        ("Slide 2: leave it as it is, but slide 3 shorter", {3}, {2}),
        ("Slide 2: não mude", set(), {2}),
        ("Slide 2: mantenha o título e mude o texto", {2}, set()),
        ("Fix slide 3, don't change slide 4", {3}, {4}),
        ("Mude o slide 3, mantenha o slide 4", {3}, {4}),
        ("slide 100 e slide 2024", {100}, set()),
    ],
)
def test_the_slides_of_a_note(note: str, wanted: set[int], kept: set[int]) -> None:
    named = read_named_slides([note])
    assert (named.wanted, named.kept) == (wanted, kept)


# Scenario: A number that no slide has is told
@pytest.mark.parametrize(
    ("note", "missing"),
    [
        ("Slide 99: apague", (99,)),
        ("Não mexa no slide 12, mude os slides 2 e 9", (9, 12)),
        ("Encurte os slides 5-40", (40,)),
        ("Mude o slide 8", ()),
        ("A foto 16 do álbum, em 2030", ()),
        ("Encurte 50% do slide 3", ()),
        ("Slide 7, 150 caracteres", ()),
    ],
)
def test_numbers_no_slide_has(note: str, missing: tuple[int, ...]) -> None:
    assert read_named_slides([note]).missing(range(1, 9)) == missing


# Scenario: A revision of the texts leaves alone what it is told to
@pytest.mark.parametrize(
    ("notes", "scope"),
    [
        (["Slides 1 e 5. Não mexa nos slides 2, 3 e 4"], {1, 5}),
        (["Mais curto. Não mexa nos slides 2 e 3"], {1, 4, 5}),
        (["Não mexa no slide 12"], {1, 2, 3, 4, 5}),
        (["Mais curto"], None),
    ],
)
def test_the_scope_of_a_text_revision(notes: list[str], scope: set[int] | None) -> None:
    slides = [{"slide_index": number} for number in range(1, 6)]
    state = {"localized_slides": slides, "slide_drafts": slides}
    assert revision_scope(state, notes) == scope
