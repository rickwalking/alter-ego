"""How many points a text says its slide has, in Portuguese and in English.

"Estas cinco escolhas", "5 passos" and "four simple steps" count what the slide lists.
"Inaugurada em 1750", "5 minutos", "mais de 5 erros" and "os 3 riscos da OMS" say
something about the subject, so nobody may change them.

Pure: no DB, no LLM.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import pairwise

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
_NAMED = re.compile(r"\s+(?:[\w-]+\s+){0,2}[\w-]+\s*[:,(]\s*(?P<names>[^.!?\n]+)")
_BETWEEN_NAMES = re.compile(r",\s+(?:(?:e|and)\s+)?|\s+(?:e|and)\s+")
_ANY_NUMBER = re.compile(
    rf"(?<!\w)(?:{'|'.join(_VALUES)}|\d{{1,2}})(?!\w)", re.IGNORECASE
)
_ANY_COUNT = re.compile(
    rf"(?<!\$ ){_NUMBER}{_GAP}(?!(?:{_LINKS}|{_NOT_POINTS})\b)(?P<noun>[^\W\d]+)",
    re.IGNORECASE,
)
_ABOUT_BEFORE = re.compile(
    r"(?:\b(?:mais|menos|cerca|perto|além) de|\b(?:dos|das|até|quase|em|sem|ou|a|e)"
    r"|\b(?:more|less|fewer) than|\b(?:of the|out of|about|nearly|over|up to)"
    r"|\b(?:in|without|or|and|to)"
    r"|\d%?)(?:\*\*|</?strong>|\s)*$",
    re.IGNORECASE,
)
_OF_A_NAME_AFTER = re.compile(
    r"^(?:\s+[a-zà-ÿ]+){0,2}?\s+(?:d[aeo]s?|pel[ao]s?|n[ao]s?|of|by|from|in)"
    r"\s+(?:the\s+)?[A-ZÀ-Ý]"
)

_ITEM_NOUN_WORDS = (
    "ajustes alertas aprendizados atitudes avisos checagens coisas conselhos "
    "cuidadinhos cuidados dicas erros escolhas fatos gestos hábitos ideias itens "
    "jeitos lembretes lições maneiras mitos motivos passinhos passos perguntas "
    "pontos práticas razões segredos sinais tópicos truques verificações vilões "
    "adjustments checks choices culprits errors facts habits ideas items lessons "
    "mistakes moves myths pointers points practices questions reasons reminders "
    "secrets signs steps takeaways things tips tricks warnings ways "
)
_ITEM_NOUNS = frozenset(_ITEM_NOUN_WORDS.split())
"""What a carousel is made of. A cover that counts changes, rules, risks or stages may
report a fact, so those are left out."""

_OPENS = re.compile(
    r"(?:^|[.!?:\n])\s*"
    r"(?:(?:aprenda|aqui estão|confira|conheça|corrija|descubra|evite|faça|guarde|leia"
    r"|leve|revise|salve|são|siga|use|veja"
    r"|avoid|check|fix|follow|here are|keep|learn|meet|review|save|see|take|try)\s+)?"
    r"(?:(?:as|os|meus|minhas|seus|suas|my|the|your)\s+)?$",
    re.IGNORECASE,
)
_MARKS = re.compile(r"\*\*|</?strong>", re.IGNORECASE)
_THESE = re.compile(r"\b(?:estas|estes|essas|esses|these|those)\s+$", re.IGNORECASE)
_WORD = re.compile(r"[^\W_]+")
_NUMBERED = re.compile(
    r"\s*(?:\*\*|<strong>)?#?(?P<place>\d{1,2})\s*(?:[.):\u2013\u2014-]|º|ª)\s"
)
_PLACES = (
    "primeiro primeira first",
    "segundo segunda second",
    "terceiro terceira third",
    "quarto quarta fourth",
    "quinto quinta fifth",
    "sexto sexta sixth",
    "sétimo sétima seventh",
    "oitavo oitava eighth",
    "nono nona ninth",
    "décimo décima tenth",
)
_ORDINALS = {
    word: place for place, words in enumerate(_PLACES, 1) for word in words.split()
}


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
        value = _value(match["number"])
        found.append(
            PromisedCount(value, match["noun"].casefold(), match.span("number"))
        )
    return tuple(found)


def announces_items(text: str, promised: PromisedCount) -> bool:
    """Whether ``text`` opens a sentence with a number of items, as a cover does.

    "5 erros que..." and "Confira os 5 erros" do, and so does "estes 5 erros". "A lei
    pune 5 erros" says something about the subject.
    """
    noun = _MARKS.sub("", promised.noun).split()
    is_item = any(word in _ITEM_NOUNS for word in noun) or noun[0].startswith("formas")
    before = _MARKS.sub("", text[: promised.span[0]])
    return is_item and bool(_THESE.search(before) or _OPENS.search(before))


def names_them(text: str, promised: PromisedCount) -> bool:
    """Whether the sentence goes on to name as many things as it counts."""
    after = _MARKS.sub("", text[promised.span[1] :])
    named = _NAMED.match(after)
    if named is None:
        return False
    return len(_BETWEEN_NAMES.split(named["names"])) == promised.value


def ordinals_said(text: str) -> frozenset[int]:
    """The places ``text`` gives its item: "primeiro erro", "mistake five", "3. Mix"."""
    words = _WORD.findall(_MARKS.sub("", text).casefold())
    numbered = _NUMBERED.match(text)
    return frozenset(
        [_ORDINALS[word] for word in words if word in _ORDINALS]
        + ([int(numbered["place"])] if numbered else [])
        + [
            _VALUES[after]
            for noun, after in pairwise(words)
            if after in _VALUES and _is_one_item(noun)
        ]
    )


def _is_one_item(word: str) -> bool:
    return f"{word}s" in _ITEM_NOUNS


def the_only_count(text: str, value: int) -> PromisedCount | None:
    """The one place where ``text`` counts ``value`` of something, whatever it is.

    For the translation of a promise. A price, a time, a share or a number said twice
    gives none.
    """
    found = [
        match
        for match in _ANY_COUNT.finditer(text)
        if _value(match["number"]) == value
        and not _ABOUT_BEFORE.search(text[: match.start()])
    ]
    said = [match for match in _ANY_NUMBER.finditer(text) if _value(match[0]) == value]
    if len(found) != 1 or len(said) != 1:
        return None
    (match,) = found
    return PromisedCount(value, match["noun"].casefold(), match.span("number"))


def _value(number: str) -> int:
    return _VALUES.get(number.casefold()) or int(number)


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


__all__ = [
    "PromisedCount",
    "announces_items",
    "names_them",
    "ordinals_said",
    "promised_counts",
    "the_only_count",
    "with_count",
]
