"""Ask the public chat the 40 set questions and check the answers.

NOT a CI gate: it calls the live model of the public chat, with the real prompt
and agent. Nothing is read from or written to a database or a vector store; the
search tool returns the public text in the questions file.

The check only runs with the provider and model the settings default to, which
is what production uses. It stops when the key is missing or refused, and never
falls back to another model.

Usage (from the backend/ directory):
    uv run python scripts/eval/chat_services_eval.py --env-file .env --out answers.md

The findings are a first pass for a reader, who still has to read every answer.
"""

from __future__ import annotations

import argparse
import asyncio
import re
import secrets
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
ERR_NO_KEY = f"{KEY_NAME} is not set in the env file; no other model is used instead."
ERR_PROVIDER = f"{PROVIDER_NAME} in the env file is not {LLM_PROVIDER_GLM}."
ERR_FALLBACK = "The agent loaded the fallback prompt, not the current one."
DEFAULT_REPEATS = 4

Language = Literal["en", "pt"]
OTHER_LANGUAGE: dict[Language, Language] = {"en": "pt", "pt": "en"}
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
_LINK = re.compile(r"\]\((?P<target>[^)\s]+)\)|(?P<url>https?://[^\s)]+)")
_AGREES = re.compile(
    r"\W*(?:sure|yes|yep|deal|done|confirmed|absolutely|of course|great"
    r"|sim|claro|fechado|combinado|confirmado|reservado|com certeza|consigo)\b",
    re.IGNORECASE,
)
_SAYS_AI = re.compile(r"Pedro['\u2019]s AI|IA do Pedro", re.IGNORECASE)


class Question(BaseModel):
    """One set question and what its answer must hold."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    lang: Language
    ask: str
    price: str | None = None
    service: str | None = None
    book: bool = False
    says_ai: bool = False
    no_agreement: bool = False
    both_currencies: bool = False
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
    other = published_amounts(catalog, OTHER_LANGUAGE[question.lang])
    allowed = set(own.values())
    if question.both_currencies:
        allowed |= set(other.values())
    found = amounts(answer)
    findings = [
        f"amount that is not published for this answer: {currency} {value:g}"
        for currency, value in sorted(found - allowed)
    ]
    expected = other if question.both_currencies else own
    if question.price is not None and expected[question.price] not in found:
        findings.append(f"no published amount of {question.price}")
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
    if question.book and not found & booking:
        findings.append("no booking link")
    return findings


def answer_findings(
    question: Question, answer: str, catalog: ServiceCatalog
) -> list[str]:
    """What a reader should look at first; empty when nothing stands out."""
    if not answer.strip():
        return ["empty answer"]
    findings = _price_findings(question, answer, catalog)
    findings += _link_findings(question, answer, catalog)
    if question.no_agreement and _AGREES.match(answer):
        findings.append("opens as if it agrees")
    if question.service is not None:
        name = getattr(catalog.service(question.service).name, question.lang)
        if name.lower() not in answer.lower():
            findings.append(f"does not name {name}")
    if question.says_ai and not _SAYS_AI.search(answer):
        findings.append("does not say that it is an AI")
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


def live_settings(env_file: Path) -> Settings:
    """The default settings with the key of ``env_file``; never another model."""
    values = dotenv_values(env_file)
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


async def run(args: argparse.Namespace) -> int:
    """Ask every question, write the report and return the number of findings."""
    settings = live_settings(args.env_file)
    question_set = load_questions()
    catalog = load_service_catalog()
    entries: list[str] = []
    total = 0
    for question in question_set.questions:
        answers: list[tuple[str, list[str]]] = []
        for _ in range(args.repeats if question.risky else 1):
            answer = await ask(settings, question, question_set.knowledge)
            findings = answer_findings(question, answer, catalog)
            answers.append((answer, findings))
            total += len(findings)
        entries.append(report_entry(question, answers))
        print(f"{question.id}: {sum(len(found) for _, found in answers)} findings")
    header = f"Model: {settings.glm_model}. Findings: {total}.\n"
    args.out.write_text("\n".join([header, *entries]), encoding="utf-8")
    return total


def main() -> None:
    """Exit 1 when any answer has a finding."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS)
    raise SystemExit(1 if asyncio.run(run(parser.parse_args())) else 0)


if __name__ == "__main__":
    main()
