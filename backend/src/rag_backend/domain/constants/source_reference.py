"""Where a source's facts are kept, and the words of a source line."""

from __future__ import annotations

SOURCE_KEY_TITLE = "title"
SOURCE_KEY_CONTENT = "content"
SOURCE_KEY_ADDRESS = "url"
SOURCE_KEY_PUBLISHER = "publisher"
SOURCE_KEY_AUTHOR = "author"
SOURCE_KEY_PUBLISHED = "published"

FACT_MAX_CHARS = 80
"""A longer name in a page's data is a description, not a name."""

PAGE_DETAILS_TIMEOUT_SECONDS = 10.0
PAGE_DETAILS_AT_ONCE = 8
LOG_PAGE_DETAILS_FAILED = "research_page_details_failed"

SOURCE_WORDS: dict[str, tuple[str, str]] = {
    "pt": ("Fonte", "Fontes"),
    "en": ("Source", "Sources"),
}
MONTHS_EN = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
MONTHS_PT = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)
COMMON_HOST_PARTS = frozenset({"blog", "news", "docs", "help", "site", "info"})
_GENERIC = (
    "a acervo an analysis and análise article artigo as author autor base brief "
    "briefing by carousel carrossel client cliente company content conteúdo da dado "
    "dados das data de desconhecida desconhecido do document documento dos e em "
    "empresa equipe estudo for fornecida fornecidas fornecido fornecidos from given "
    "in interna internal internet interno material notas notes o of on os owner "
    "pesquisa provided própria próprio public pública público relatório report "
    "research sem source study supplied team tema text texto the to topic unknown "
    "user usuário web "
)
GENERIC_SOURCE_WORDS = frozenset(_GENERIC.split())


__all__ = [
    "COMMON_HOST_PARTS",
    "FACT_MAX_CHARS",
    "GENERIC_SOURCE_WORDS",
    "LOG_PAGE_DETAILS_FAILED",
    "MONTHS_EN",
    "MONTHS_PT",
    "PAGE_DETAILS_AT_ONCE",
    "PAGE_DETAILS_TIMEOUT_SECONDS",
    "SOURCE_KEY_ADDRESS",
    "SOURCE_KEY_AUTHOR",
    "SOURCE_KEY_CONTENT",
    "SOURCE_KEY_PUBLISHED",
    "SOURCE_KEY_PUBLISHER",
    "SOURCE_KEY_TITLE",
    "SOURCE_WORDS",
]
