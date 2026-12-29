"""How many points a text says its slide has, in Portuguese and in English.

"Estas cinco escolhas", "5 passos" and "four simple steps" count what the slide lists.
"Inaugurada em 1750", "5 minutos", "mais de 5 erros" and "os 3 riscos da OMS" say
something about the subject, so nobody may change them.

Pure: no DB, no LLM.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_PT = {
    "dois": 2,
    "duas": 2,
    "três": 3,
    "quatro": 4,
    "cinco": 5,
    "seis": 6,
    "sete": 7,
    "oito": 8,
    "nove": 9,
    "dez": 10,
    "onze": 11,
    "doze": 12,
}
_EN = {
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
}
_VALUES = {**_PT, **_EN}
_FEWEST_REWRITTEN = 3
"""Portuguese has two words for 2, by gender, so the model writes that one."""

_POINT_NOUNS = (
    "ações|ajustes|alertas|aprendizados|atitudes|avisos|benefícios|caminhos|causas"
    "|checagens|coisas|conselhos|critérios|cuidadinhos|cuidados|decisões|detalhes|dicas"
    "|erros|escolhas|etapas|fatores|fatos|gestos|hábitos|ideias|itens|jeitos|lembretes"
    "|lições|maneiras|mitos|motivos|mudanças|passinhos|passos|perguntas|pontos|práticas"
    "|prioridades|razões|regras|riscos|segredos|sinais|tópicos|truques|vantagens"
    "|verificações|vilões"
    "|formas (?:de|para) \\w+[aeio]r"
    "|actions|adjustments|advantages|benefits|causes|changes|checks|choices|criteria"
    "|culprits|decisions|details|errors|factors|facts|habits|ideas|items|lessons"
    "|mistakes|moves|myths|pointers|points|practices|precautions|priorities|questions"
    "|reasons|reminders|risks|rules|secrets|signs|steps|takeaways|things|tips|tricks"
    "|warnings|ways"
)
_NOT_POINTS = (
    "anos|dias|horas|meses|minutos|segundos|semanas|vezes|reais"
    "|days|hours|minutes|months|seconds|times|weeks|years|dollars"
)
_GAP = r"(?:\*\*|</?strong>|\s)+"
_LINKS = (
    "a|as|com|da|das|de|do|dos|e|em|na|nas|no|nos|o|os|ou|para|por|que|sem"
    "|and|at|by|for|from|in|of|on|or|that|the|to|with"
)
_NUMBER = rf"(?<![\w.,$/-])(?P<number>{'|'.join(_VALUES)}|\d{{1,2}})(?![\w.,%/-])"
_COUNT = re.compile(
    rf"(?P<these>\b(?:estas|estes|essas|esses|these|those){_GAP})?{_NUMBER}{_GAP}"
    rf"(?P<noun>(?:(?!(?:{_LINKS}|{_NOT_POINTS})\b)[\w-]+{_GAP})?(?:{_POINT_NOUNS})\b"
    rf"|(?(these)(?!(?:{_LINKS}|{_NOT_POINTS})\b)[^\W\d]+|(?!)))",
    re.IGNORECASE,
)
_ABOUT_BEFORE = re.compile(
    r"(?:\b(?:mais|menos|cerca|perto|além) de|\b(?:dos|das|até|quase|em|sem|ou|a|e)"
    r"|\b(?:more|less|fewer) than|\b(?:of the|out of|about|nearly|over|up to|in|without|or|and|to)"
    r"|\d%?)(?:\*\*|</?strong>|\s)*$",
    re.IGNORECASE,
)
_OF_A_NAME_AFTER = re.compile(
    r"^(?:\s+[a-zà-ÿ]+){0,2}?\s+(?:d[aeo]s?|pel[ao]s?|n[ao]s?|of|by|from|in)"
    r"\s+(?:the\s+)?[A-ZÀ-Ý]"
)


@dataclass(frozen=True)
class PromisedCount:
    """A number in a text that counts the points of its slide."""

    value: int
    noun: str
    span: tuple[int, int]


def promised_counts(text: str) -> tuple[PromisedCount, ...]:
    """The numbers of ``text`` that count points, not a name or a range."""
    found: list[PromisedCount] = []
    for match in _COUNT.finditer(text):
        if _ABOUT_BEFORE.search(text[: match.start()]):
            continue
        if _OF_A_NAME_AFTER.match(text[match.end() :]):
            continue
        number = match["number"].casefold()
        value = _VALUES.get(number) or int(number) if number else 0
        found.append(
            PromisedCount(value, match["noun"].casefold(), match.span("number"))
        )
    return tuple(found)


def _written_like(original: str, count: int) -> str:
    if original.isdigit():
        return str(count)
    words = _PT if original.casefold() in _PT else _EN
    word = next(name for name, value in words.items() if value == count)
    if original.isupper():
        return word.upper()
    return word.capitalize() if original[0].isupper() else word


def with_count(text: str, promised: PromisedCount, count: int) -> str:
    """``text`` with ``count`` for the promised number, written the same way.

    A count no single word fits stays as it is, for the model to write.
    """
    if not _FEWEST_REWRITTEN <= count <= max(_VALUES.values()):
        return text
    start, end = promised.span
    return text[:start] + _written_like(text[start:end], count) + text[end:]


__all__ = ["PromisedCount", "promised_counts", "with_count"]
