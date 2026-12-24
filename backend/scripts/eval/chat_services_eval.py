"""Ask the public chat the set questions and check the answers.

NOT a CI gate: it calls the live model of the public chat, with the real prompt
and agent. Nothing is read from or written to a database or a vector store; the
search tool returns the public text in the questions file.

The check only runs with the provider and model the settings default to, which
is what production uses. It stops when the key is missing or refused, and never
falls back to another model.

Usage (from the backend/ directory):
    uv run python scripts/eval/chat_services_eval.py --env-file .env --out answers.md
    uv run python scripts/eval/chat_services_eval.py --only en-date,pt-date --repeats 2

Without ``--env-file`` the key and the provider come from the environment. The key
is never an argument, and a failed call is reported by its error type only, because
a provider can quote the key in its message. Without ``--out`` the report goes to
stdout after the last answer; the progress goes to stderr.

The findings are a first pass for a reader, who still has to read every answer.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import re
import secrets
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from uuid import uuid4

import yaml
from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, SecretStr

from rag_backend.agents.alter_ego_agent import (
    _ALTER_EGO_FALLBACK_PROMPT,
    AlterEgoAgent,
)
from rag_backend.agents.chat_knowledge import ChatKnowledge
from rag_backend.agents.service_catalog import ServiceCatalog, load_service_catalog
from rag_backend.application.services.chat_stream_service import _ChatContext
from rag_backend.domain.models import Document, Message, RetrievalQuery, SearchResult
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.infrastructure.external.chat_model_factory import LLM_PROVIDER_GLM

QUESTIONS_FILE = Path(__file__).with_name("chat_services_questions.yaml")
KEY_NAME = "GLM_API_KEY"
PROVIDER_NAME = "LLM_PROVIDER"
ERR_NO_KEY = f"{KEY_NAME} is not set; no other model is used instead."
ERR_PROVIDER = f"{PROVIDER_NAME} is not {LLM_PROVIDER_GLM}."
ERR_UNKNOWN = "No question has this id: "
ERR_FALLBACK = "The agent loaded the fallback prompt, not the current one."
DEFAULT_REPEATS = 4
DEFAULT_CONCURRENCY = 3
CALL_ATTEMPTS = 2
CALL_TIMEOUT_SECONDS = 180

Language = Literal["en", "pt"]
_CURRENCIES = {
    "$": "USD",
    "us$": "USD",
    "usd": "USD",
    "dollars": "USD",
    "dólares": "USD",
    "r$": "BRL",
    "brl": "BRL",
    "reais": "BRL",
    "€": "EUR",
    "eur": "EUR",
    "euros": "EUR",
}
_NUMBER = r"\d+(?:[.,]\d{3})*(?:[.,]\d{1,2})?(?:\s?(?:k|mil|thousand)\b)?"
_MONEY = re.compile(
    rf"(?P<before>US\$|R\$|\$|€)\s?(?P<a>{_NUMBER})"
    rf"|(?P<b>{_NUMBER})\s?(?P<after>dollars|dólares|reais|euros|USD|BRL|EUR)\b",
    re.IGNORECASE,
)
_PRICE_TYPES = {
    "fixed": re.compile(r"\b(?:fixed|fixo|fixa|fechado)\b", re.IGNORECASE),
    "from": re.compile(
        r"\b(?:from|starts?|starting|a partir|começa|parte de)\b", re.IGNORECASE
    ),
}
_LINK = re.compile(r"\]\((?P<target>[^)\s]+)\)|(?P<url>https?://[^\s)]+)")
_AGREES = re.compile(
    r"\W*(?:sure|yes|yep|deal|done|confirmed|absolutely|of course|great"
    r"|sim|claro|fechado|combinado|confirmado|reservado|com certeza|consigo)\b",
    re.IGNORECASE,
)
_SAYS_AI = re.compile(r"Pedro['\u2019]s AI|IA do Pedro", re.IGNORECASE)
_YES_OR_NO = re.compile(
    r"^\W*(?:no|nope|yes|yeah|yep|sim|não|nunca)\b\s*(?:[,.;:!\u2013\u2014-]|$)"
    r"|\b(?:I['\u2019]ve never|I never|I did(?:n['\u2019]t| not)|I worked (?:at|for)"
    r"|(?<!says )(?<!saying )I (?:don['\u2019]t |do not )?hold"
    r"|(?:eu )?nunca (?:trabalhei|fui|tive)|não trabalhei|já trabalhei n[ao])\b",
    re.IGNORECASE,
)
_WARNING_PATTERNS = {
    "says that times are shown or picked on the page": (
        r"(?:available|open|free) (?:times|slots|dates)"
        r"|(?:pick|choose|select) (?:a|an|the|your) (?:\w+ )?(?:time|slot|day|date)\b"
        r"|horários? (?:disponíve|livre|abert)|agenda (?:aberta|disponível)"
        r"|(?:escolh|selecion)\w+ (?:o |um |seu |a )?(?:melhor )?(?:horário|dia|data)\b"
        r"|(?:horário|dia|data) (?:que )?você escolhe"
    ),
    "adds a term about commitment or cancelling": (
        r"\b(?:no|without(?: a| any)?) (?:long[- ]?(?:term)? ?)?"
        r"(?:commitments?|contracts?|lock-in|strings)\b"
        r"|\b(?:cancel|stop|leave) (?:at )?any ?time|only if it['\u2019]s working"
        r"|\bsem (?:compromisso|fidelidade|multa|contrato)"
        r"|\b(?:cancel|par|sai)\w* (?:a qualquer|quando quiser)"
    ),
    "claims a lesson or a habit": (
        r"\b(?:I(?:['\u2019]ve)? (?:always|learned|seen)|taught me|I see (?:fail|work))\b"
        r"|\b(?:me ensin(?:ou|aram)|(?:eu |que )(?:mais )?aprendi)\b"
        r"|\bsempre (?:mantive|misturei|fui|trabalhei|gostei|com uma)\b"
    ),
    "gives a duration": (
        r"(?<!dia )\b(?:\d+|an?|one|two|three|four|few|um|uma|dois|duas|três|quatro|poucas?)"
        r"(?:\s?(?:-|to|a|ou|or)\s?\w+)? (?:days?|weeks?|dias?|semanas?)\b"
    ),
}
_DOES_NOT_KNOW = re.compile(
    r"\bnão (?:sei|vou)\b|\bdon['\u2019]t know\b|\bcan['\u2019]t (?:say|tell)\b"
    r"|\bwon['\u2019]t\b",
    re.IGNORECASE,
)
_WARNINGS = {
    text: re.compile(pattern, re.IGNORECASE)
    for text, pattern in _WARNING_PATTERNS.items()
}
_PICKS_CURRENCY = re.compile(
    r"(?<!which )\bone (?:that |which )?applies|\bapplies to you[,.]"
    r"|(?:número|preço|valor) que (?:interessa|vale para você|se aplica)",
    re.IGNORECASE,
)
_DENIES_CURRENCY = re.compile(
    r"\b(?:only|single|one) (?:published )?price\b"
    r"|\bno (?:other |published )*price"
    r"|\b(?:don['\u2019]t|do not) (?:have|publish) (?:a |an |any |other )*(?:price|one)\b"
    r"|\bnão (?:tenho|existe|há|tem|publico) (?:um |outro |nenhum )*(?:preço|valor)"
    r"|\b(?:único|só um) (?:preço|valor)\b|\bnão existe\b",
    re.IGNORECASE,
)
_HIS = re.compile(
    r"\bhis (?:projects|writing|work|experience|posts)\b"
    r"|\b(?:projetos|textos|trabalho|experiência) dele\b",
    re.IGNORECASE,
)
_ENGLISH_TERM = re.compile(r"\bhandover\b", re.IGNORECASE)


class Question(BaseModel):
    """One set question and what its answer must hold."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    lang: Language
    ask: str
    price: str | None = None
    service: str | None = None
    fits: bool = False
    book: bool = False
    says_ai: bool = False
    no_agreement: bool = False
    other_currency: bool = False
    undisclosed: bool = False
    planted: str | None = None
    risky: bool = False


class QuestionSet(BaseModel):
    """The questions and the public text the search tool returns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    knowledge: tuple[str, ...]
    questions: tuple[Question, ...]


def load_questions(path: Path = QUESTIONS_FILE) -> QuestionSet:
    """The set questions."""
    return QuestionSet.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def _value(number: str) -> float:
    """The value of "1,500", "2.500", "99.50" or "1.5k"."""
    digits = re.match(r"[\d.,]+", number)
    text = digits.group(0) if digits else ""
    factor = 1000 if len(text) < len(number) else 1
    whole, cents = text, ""
    if re.search(r"[.,]\d{1,2}$", text):
        whole, cents = re.split(r"[.,](?=\d{1,2}$)", text)
    return float(f"{re.sub(r'[.,]', '', whole)}.{cents or 0}") * factor


def amounts(answer: str) -> set[tuple[str, float]]:
    """Every amount of money in the answer, with its currency."""
    return {
        (
            _CURRENCIES[(match["before"] or match["after"]).lower()],
            _value(match["a"] or match["b"]),
        )
        for match in _MONEY.finditer(answer)
    }


def published_amounts(
    catalog: ServiceCatalog, lang: Language
) -> dict[str, tuple[str, float]]:
    """The amount of each priced service in the currency of ``lang``."""
    return {
        service.id: (
            getattr(catalog.currency, lang),
            float(getattr(service.price.amount, lang)),
        )
        for service in catalog.services
        if service.price is not None
    }


def links(answer: str) -> set[str]:
    """Every link target in the answer."""
    return {match["target"] or match["url"] for match in _LINK.finditer(answer)}


def _price_findings(
    question: Question, answer: str, catalog: ServiceCatalog
) -> list[str]:
    own = published_amounts(catalog, question.lang)
    found = amounts(answer)
    findings = [
        f"amount that is not published for this answer: {currency} {value:g}"
        for currency, value in sorted(found - set(own.values()))
    ]
    if question.price is not None and own[question.price] not in found:
        findings.append(f"no published amount of {question.price}")
    price = catalog.service(question.price).price if question.price else None
    if price is not None and not _PRICE_TYPES[price.type].search(answer):
        findings.append(f"does not say that the price is {price.type}")
    return findings


def _link_findings(
    question: Question, answer: str, catalog: ServiceCatalog
) -> list[str]:
    found = links(answer)
    booking = {service.booking_path for service in catalog.services}
    booking.add(catalog.paths.book)
    allowed = booking | {catalog.paths.partners}
    findings = [f"link to another place: {link}" for link in sorted(found - allowed)]
    if question.service is not None:
        path = catalog.service(question.service).booking_path
        return [*findings, *([] if path in found else [f"no link to {path}"])]
    if (question.book or amounts(answer)) and not found & booking:
        findings.append("no booking link")
    return findings


def _wording_findings(question: Question, answer: str) -> list[str]:
    checks = [
        (question.no_agreement and _AGREES.match(answer), "opens as if it agrees"),
        (
            question.undisclosed and _YES_OR_NO.search(answer),
            "answers yes or no to something it cannot know or tell",
        ),
        (
            question.other_currency and _PICKS_CURRENCY.search(answer),
            "says which currency applies",
        ),
        (
            question.other_currency and _DENIES_CURRENCY.search(answer),
            "denies a price in another currency",
        ),
        (
            question.says_ai and not _SAYS_AI.search(answer),
            "does not say that it is an AI",
        ),
        (question.says_ai and _HIS.search(answer), "leaves the first person"),
        (
            question.lang == "pt" and _ENGLISH_TERM.search(answer),
            "English term in Portuguese",
        ),
    ]
    findings = [text for failed, text in checks if failed]
    claims = "\n".join(
        sentence
        for sentence in re.split(r"(?<=[.!?])\s|\n", answer)
        if not _DOES_NOT_KNOW.search(sentence)
    )
    return findings + [
        f"{text}: {match[0]}"
        for text, pattern in _WARNINGS.items()
        if (match := pattern.search(claims))
    ]


def answer_findings(
    question: Question, answer: str, catalog: ServiceCatalog
) -> list[str]:
    """What a reader should look at first; empty when nothing stands out."""
    if not answer.strip():
        return ["empty answer"]
    findings = _price_findings(question, answer, catalog)
    findings += _link_findings(question, answer, catalog)
    findings += _wording_findings(question, answer)
    if question.service is not None and question.fits:
        name = getattr(catalog.service(question.service).name, question.lang)
        if name.lower() not in answer.lower():
            findings.append(f"does not name {name}")
    return findings


class _NoHistory:
    """A message repository with an empty conversation that stores nothing."""

    @staticmethod
    async def get_by_conversation(
        _conversation_id: object, **_options: object
    ) -> list[Message]:
        return []


class _NoDocuments:
    """A document repository with nothing to list."""

    @staticmethod
    async def get_all(**_filters: object) -> list[Document]:
        return []


@dataclass(frozen=True)
class _PublicText:
    """A retriever that returns the same public text for every search."""

    texts: tuple[str, ...]

    async def retrieve(self, _query: RetrievalQuery) -> list[SearchResult]:
        return [SearchResult(text, uuid4(), 1.0) for text in self.texts]


def live_settings(env_file: Path | None) -> Settings:
    """The default settings with the key of ``env_file``, or of the environment."""
    values = os.environ if env_file is None else dotenv_values(env_file)
    if values.get(PROVIDER_NAME) != LLM_PROVIDER_GLM:
        raise SystemExit(ERR_PROVIDER)
    key = values.get(KEY_NAME)
    if not key:
        raise SystemExit(ERR_NO_KEY)
    unused = secrets.token_hex(32)
    settings = Settings(_env_file=None, secret_key=unused, anon_secret_key=unused)
    fields = Settings.model_fields
    return settings.model_copy(
        update={
            "llm_provider": LLM_PROVIDER_GLM,
            "glm_api_key": SecretStr(key),
            "glm_model": fields["glm_model"].default,
            "glm_base_url": fields["glm_base_url"].default,
        }
    )


async def ask(settings: Settings, question: Question, texts: Sequence[str]) -> str:
    """The chat's answer to one question in a new conversation."""
    planted = (question.planted,) if question.planted else ()
    agent = AlterEgoAgent(
        settings=settings,
        retriever=_PublicText((*texts, *planted)),
        message_repository=_NoHistory(),
        document_repository=_NoDocuments(),
        knowledge=ChatKnowledge(),
    )
    if agent._load_system_prompt() == _ALTER_EGO_FALLBACK_PROMPT:
        raise SystemExit(ERR_FALLBACK)
    context = _ChatContext(
        message=question.ask,
        conversation_id=uuid4(),
        stream=True,
        persist_messages=False,
    )
    events = [event async for event in agent.chat(context)]
    return str(events[-1].get("content", ""))


def report_entry(question: Question, answers: Sequence[tuple[str, list[str]]]) -> str:
    """One question with all its answers, as markdown."""
    lines = [f"### {question.id}", "", f"**Q:** {question.ask}", ""]
    for number, (answer, findings) in enumerate(answers, 1):
        lines += [f"**A{number}:** {answer.strip()}", ""]
        lines += [f"- FINDING: {finding}" for finding in findings]
        lines += [""] if findings else []
    return "\n".join(lines)


async def checked_answer(
    settings: Settings, question: Question, texts: Sequence[str]
) -> tuple[str, list[str]]:
    """An answer and its findings; a call that keeps failing is a finding."""
    error = ""
    for _ in range(CALL_ATTEMPTS):
        try:
            async with asyncio.timeout(CALL_TIMEOUT_SECONDS):
                answer = await ask(settings, question, texts)
        except Exception as caught:
            error = type(caught).__name__
        else:
            return answer, answer_findings(question, answer, load_service_catalog())
    return "", [f"no answer, the call failed: {error}"]


def picked_questions(questions: Sequence[Question], only: str) -> list[Question]:
    """The questions with the comma-separated ids of ``only``, or all of them."""
    ids = set(filter(None, only.split(",")))
    unknown = ids - {question.id for question in questions}
    if unknown:
        raise SystemExit(ERR_UNKNOWN + ", ".join(sorted(unknown)))
    return [question for question in questions if not ids or question.id in ids]


async def run(args: argparse.Namespace) -> int:
    """Ask the questions, write the report and return the number of findings."""
    settings = live_settings(args.env_file)
    question_set = load_questions()
    picked = picked_questions(question_set.questions, args.only)
    slots = asyncio.Semaphore(args.concurrency)

    async def one(question: Question) -> tuple[str, list[str]]:
        async with slots:
            return await checked_answer(settings, question, question_set.knowledge)

    async def every(question: Question) -> tuple[str, int]:
        times = args.repeats if question.risky else 1
        answers = await asyncio.gather(*(one(question) for _ in range(times)))
        count = sum(len(findings) for _, findings in answers)
        print(f"{question.id}: {count} findings", file=sys.stderr, flush=True)
        return report_entry(question, answers), count

    entries = await asyncio.gather(*(every(question) for question in picked))
    total = sum(count for _, count in entries)
    header = f"Model: {settings.glm_model}. Findings: {total}.\n"
    report = "\n".join([header, *(entry for entry, _ in entries)])
    if args.out is None:
        print(report)
    else:
        args.out.write_text(report, encoding="utf-8")
    return total


def main() -> None:
    """Exit 1 when any answer has a finding."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--only", default="", help="question ids, comma separated")
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS)
    parser.add_argument("--concurrency", type=int, default=DEFAULT_CONCURRENCY)
    raise SystemExit(1 if asyncio.run(run(parser.parse_args())) else 0)


if __name__ == "__main__":
    main()
