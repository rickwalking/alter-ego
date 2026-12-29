"""Source lines say only what is known.

Feature: real_sources_ae0782.feature
"""

from __future__ import annotations

import json

import pytest

from rag_backend.domain.page_details import PageDetails, read_page_details
from rag_backend.domain.source_lines import SourceBook
from rag_backend.domain.source_reference import (
    SourceReference,
    clean_fact,
    day_in_address,
    iso_day,
    labelled_texts,
    reference_of,
)

_OPENAI = SourceReference(
    address="https://www.openai.com/index/agents",
    title="Introducing agents",
    publisher="OpenAI",
    author="Ana Lima",
    published="2026-03-05",
)
_VERGE = tuple(
    SourceReference(address=f"https://www.theverge.com/{day}", published=day)
    for day in ("2026-01-02", "2026-01-03")
)
_BOOK = SourceBook(
    references=(_OPENAI, *_VERGE),
    given="Pesquisa da Gartner de 2025. Veja os dados da empresa.",
)


@pytest.mark.parametrize(
    ("written", "shown"),
    [
        # Scenario: A known source is written with what is known
        (
            "Corta 40%. Fonte: OpenAI, 28/12/2026.",
            "Corta 40%. Fonte: OpenAI, 05/03/2026, openai.com.",
        ),
        ("Source: OpenAI", "Source: OpenAI, March 5, 2026, openai.com"),
        ("Veja (fonte: openai).", "Veja (Fonte: OpenAI, 05/03/2026, openai.com)."),
        ("Fonte: Introducing agents", "Fonte: OpenAI, 05/03/2026, openai.com"),
        # Scenario: Text the author wrote is never a source
        ("Corta 40%.\nFonte: conteúdo fornecido, 28/12/2026", "Corta 40%."),
        ("Corta.\nFonte: análise interna\nSiga.", "Corta.\nSiga."),
        ("Corta 40% (Fonte: dados da empresa).", "Corta 40%."),
        ("Corta. Fonte: conteúdo fornecido. Depois siga.", "Corta. Depois siga."),
        ("It cuts. Source: provided content, May 1, 2026", "It cuts."),
        ("Segundo o conteúdo fornecido, sem data, o time ganhou.", "O time ganhou."),
        ("O time, segundo o conteúdo fornecido, ganhou.", "O time ganhou."),
        ("According to the provided content, teams win.", "Teams win."),
        # Scenario: A name the author's text mentions may stay
        ("Fonte: Gartner, 2025", "Fonte: Gartner, 2025"),
        # Scenario: A date nobody gave is taken out
        ("Fonte: Gartner, 28/12/2026. Veja mais.", "Fonte: Gartner. Veja mais."),
        ("Fonte: 2025", ""),
        # Scenario: Two pages of one site are not mixed up
        ("Fonte: The Verge", "Fonte: theverge.com"),
        (
            "Fontes: OpenAI e The Verge",
            "Fontes: OpenAI, 05/03/2026, openai.com; theverge.com",
        ),
        ("Vá direto à fonte: leia o artigo.", "Vá direto à fonte: leia o artigo."),
        ("Open source: it is free", "Open source: it is free"),
        ("", ""),
    ],
)
def test_a_source_line_says_what_is_known(written: str, shown: str) -> None:
    assert _BOOK.settle(written) == shown
    assert _BOOK.settle(shown) == shown


def test_a_text_that_is_json_stays_json() -> None:
    written = json.dumps({
        "body": "Corta.\nFonte: conteúdo fornecido, 28/12/2026",
        "tip": "Fonte: OpenAI",
    })

    assert json.loads(_BOOK.settle(written)) == {
        "body": "Corta.",
        "tip": "Fonte: OpenAI, 05/03/2026, openai.com",
    }


# Scenario: The caption and the blog give the whole address
def test_a_full_line_has_the_author_and_the_address() -> None:
    assert _BOOK.settle("Fonte: OpenAI", full=True) == (
        "Fonte: OpenAI, Ana Lima, 05/03/2026, https://www.openai.com/index/agents"
    )


def test_a_source_without_known_facts_is_its_site() -> None:
    page = reference_of({"url": "https://example.org/a", "title": "x" * 200})

    assert page is not None
    assert (page.line("pt"), page.title) == ("example.org", "")


@pytest.mark.parametrize("url", ["", "nota", "ftp://a.com", "https://"])
def test_text_without_an_address_has_no_reference(url: str) -> None:
    assert reference_of({"title": "Minhas notas", "url": url}) is None


def test_the_outline_reads_which_text_is_from_a_page() -> None:
    page = {"content": "Lançou.", "url": _OPENAI.address, "publisher": "OpenAI"}
    typed = {"content": "Eu testei."}

    from_page, own = labelled_texts([page, typed], "pt")

    assert from_page.startswith(f"[Source: OpenAI, {_OPENAI.address}]")
    assert "not a source" in own
    assert labelled_texts([typed], "pt") == ["Eu testei."]


def test_days_that_do_not_exist_are_unknown() -> None:
    assert iso_day("2026-03-01T10:00:00Z") == "2026-03-01"
    assert [iso_day(raw) for raw in ("2026-13-01", "ontem", None)] == ["", "", ""]
    assert day_in_address("https://a.com/2026/3/9/post") == "2026-03-09"
    assert day_in_address("https://a.com/2026/03/post") == ""


def test_a_name_is_one_short_line() -> None:
    assert clean_fact(' The "New"\n Times ') == "The New Times"
    assert [clean_fact(raw) for raw in ("https://a.com/ana", "a" * 81, 3)] == [""] * 3


def _page(*tags: str, data: object = None) -> str:
    block = f'<script type="application/ld+json">{json.dumps(data)}</script>'
    return f"<html><head>{''.join(tags)}{block if data else ''}</head><p>Oi</p></html>"


# Scenario: A page says who published it, who wrote it and when
def test_the_data_of_an_article_is_read() -> None:
    article = {
        "@graph": [
            {"@type": "WebSite", "name": "Site"},
            {
                "@type": "NewsArticle",
                "datePublished": "2026-03-05T08:00:00Z",
                "author": [{"name": "Ana Lima"}, {"name": "Rui Sá"}, {"name": "Eva"}],
                "publisher": {"name": "Jornal"},
            },
        ]
    }

    assert read_page_details(_page(data=article)) == PageDetails(
        publisher="Jornal", author="Ana Lima & Rui Sá", published="2026-03-05"
    )


def test_the_meta_tags_are_read() -> None:
    page = _page(
        '<meta property="og:site_name" content="Jornal">',
        '<meta name="author" content="Ana Lima">',
        '<meta property="article:published_time" content="2026-03-05T08:00">',
    )

    assert read_page_details(page) == PageDetails(
        publisher="Jornal", author="Ana Lima", published="2026-03-05"
    )


# Scenario: A fact the page does not give stays unknown
@pytest.mark.parametrize(
    "page",
    [
        "",
        "Só texto",
        _page('<meta name="author" content="https://a.com/ana">'),
        '<script type="application/ld+json">{quebrado</script>',
        _page(data={"author": "Ana"}),
    ],
)
def test_nothing_is_guessed(page: str) -> None:
    assert read_page_details(page) == PageDetails()
