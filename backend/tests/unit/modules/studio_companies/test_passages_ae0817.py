"""Which parts of a document speak about a subject.

Gherkin: tests/features/company_knowledge_ae0817.feature
"""

from __future__ import annotations

import pytest

from rag_backend.modules.studio_companies.domain.passages import (
    MOST_DOCUMENTS,
    MOST_PASSAGES,
    PASSAGE_CHARS,
    StoredText,
    Wanted,
    find_passages,
    split_passages,
    stems,
)

pytestmark = pytest.mark.unit

_FILLING = "Texto qualquer de enchimento. " * 38


def test_words_are_compared_without_accents_and_endings() -> None:
    assert stems("Garantias da GARANTIA, para você!") == ["garant", "garant"]
    assert stems("Troca à vista em 30 e 120 dias") == ["troca", "vista", "120", "dia"]


def test_a_text_is_cut_where_it_pauses_and_nothing_is_lost() -> None:
    first, second = "a" * 700 + ".", "b" * 800
    assert split_passages(f"{first}\n\n{second}") == [first, second]
    solid = "x" * (2 * PASSAGE_CHARS + 5)
    assert [len(each) for each in split_passages(solid)] == [1200, 1200, 5]
    assert split_passages("curto") == ["curto"]
    assert split_passages("  ") == []


# Scenario: Only passages about the subject
def test_only_the_parts_about_the_subject() -> None:
    long = StoredText("Manual", f"{_FILLING}\n\nA garantia dura um ano.\n\n{_FILLING}")
    other = StoredText("Cardápio", "Pão, bolo e café.")
    (found,) = find_passages([long, other], Wanted("A garantia da loja", "café"))
    assert found.title == "Manual"
    assert len(found.passages) == 1
    assert "garantia dura um ano" in found.passages[0]
    assert find_passages([long, other], Wanted("viagens")) == ()
    assert find_passages([long, other], Wanted("de para com")) == ()


def test_rare_words_and_words_around_it_count_more() -> None:
    texts = [f"Entrega número {each}" for each in range(MOST_DOCUMENTS + 1)]
    texts.append("Entrega com frete grátis")
    documents = [StoredText(str(each), text) for each, text in enumerate(texts)]
    found = find_passages(documents, Wanted("entrega", "frete"))
    assert len(found) == MOST_DOCUMENTS
    assert found[0].title == str(MOST_DOCUMENTS + 1)


def test_there_is_a_most_and_the_order_is_the_one_of_the_document() -> None:
    parts = [f"Garantia {each}. {_FILLING}" for each in range(MOST_PASSAGES + 4)]
    document = StoredText("Manual", "\n\n".join(parts))
    (found,) = find_passages([document], Wanted("garantia"))
    assert len(found.passages) == MOST_PASSAGES
    places = [document.text.index(each) for each in found.passages]
    assert places == sorted(places)


def test_what_is_there_already_does_not_come_twice() -> None:
    document = StoredText("Manual", "A garantia dura um ano.")
    known = ("Nota\n\nA garantia dura um ano.\n\nOutra parte",)
    assert find_passages([document], Wanted("garantia", known=known)) == ()
