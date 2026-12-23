"""The text the company reads and approves before the profile may publish.

An approval names the hash of this text, so any change to it asks for a new one.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from rag_backend.domain.constants import ENCODING_UTF8
from rag_backend.domain.life_insurance_claims import citation_holds, cited_articles
from rag_backend.modules.business_profile.constants import (
    COMPLIANCE_NONE,
    ERR_NO_RECHECK,
    ERR_NO_REGISTRATION,
    ERR_NOT_APPROVED,
    ERR_TOPIC_UNSOURCED,
)
from rag_backend.modules.business_profile.domain.errors import BusinessProfileError
from rag_backend.modules.business_profile.domain.models import (
    ApprovalState,
    BusinessProfile,
    CtaSentences,
    StarterKit,
    StarterTopic,
)

_HASH = "sha256:{digest}"
_FIELD_PUBLICATION = "publication.enabled"
_FIELD_REGISTRATION = "identity.broker_registration"
_FIELD_TOPIC = "topics.{index}"
_NOT_INFORMED = "ainda não informado"
_INTRO = (
    "Leia tudo. Confira se cada frase está certa, completa e no tom da empresa. "
    "Anote o que mudar. A aprovação vale para este texto exato: se ele mudar, "
    "pedimos de novo."
)


@dataclass(frozen=True)
class StarterMaterial:
    """A profile, its kit and the text of its sources, by part name."""

    profile: BusinessProfile
    kit: StarterKit
    parts: Mapping[str, str]


def check_topics(material: StarterMaterial) -> None:
    """Raise ``BusinessProfileError`` naming the first topic without a stored source."""
    for index, topic in enumerate(material.kit.topics):
        held = topic.passages and all(
            each.part in material.parts
            and citation_holds(each.label, material.parts[each.part])
            for each in topic.passages
        )
        if not held:
            raise BusinessProfileError(
                material.kit.profile_key,
                _FIELD_TOPIC.format(index=index),
                ERR_TOPIC_UNSOURCED.format(title=topic.title),
            )


def _section(title: str, lines: Iterator[str]) -> str:
    return "\n\n".join([f"## {title}", *lines])


def _voice(material: StarterMaterial) -> Iterator[str]:
    yield material.kit.persona_description
    persona = material.profile.persona
    if persona is None:
        return
    yield f"- Frases: {persona.sentence_structure_preferences}"
    yield f"- Slides: {persona.paragraph_style}"
    yield f"- Opinião: {persona.opinion_expression}"
    tone = persona.tone_attributes
    yield (
        f"- Tom, de 0 a 1: formal {tone.formal}, de conversa {tone.conversational}, "
        f"com humor {tone.humorous}"
    )
    yield f"- Assuntos: {'; '.join(persona.expertise_areas)}"
    yield f"- Palavras que usamos: {'; '.join(persona.preferred_phrases)}"
    yield f"- Frases proibidas: {'; '.join(persona.forbidden_phrases)}"


def _calls(sentences: CtaSentences, handle: str) -> str:
    calls = " / ".join((sentences.follow, sentences.send, sentences.comment))
    return calls.format(handle=f"@{handle}")


def _fixed(profile: BusinessProfile) -> Iterator[str]:
    identity, disclaimer = profile.identity, profile.gates.footer_disclaimer
    yield f"- Quem assina: {identity.creator_name}, @{identity.handle}"
    yield f"- Registro na Susep: {identity.broker_registration or _NOT_INFORMED}"
    if disclaimer is not None:
        yield f"- Aviso no rodapé: {disclaimer.pt}"
        yield f"- Aviso em inglês: {disclaimer.en}"
    cta, handle = profile.editorial.cta, profile.identity.handle
    yield f"- Convites do último slide: {_calls(cta.pt, handle)}"
    yield f"- Convites em inglês: {_calls(cta.en, handle)}"


def _deck(kit: StarterKit) -> Iterator[str]:
    for number, slide in enumerate(kit.reference_deck, start=1):
        yield "\n".join([
            f"{number}. **{slide.title}**",
            *([f"   {slide.body}"] if slide.body else []),
            *(f"   - {point}" for point in slide.points),
            *([f"   - À mão: {'; '.join(slide.labels)}"] if slide.labels else []),
            *([f"   - Fonte: {slide.source}"] if slide.source else []),
        ])


def _quality(kit: StarterKit) -> Iterator[str]:
    for each in kit.rubric.criteria:
        yield (
            f"- **{each.name}** (peso {each.weight:.0%}, mínimo "
            f"{each.min_threshold:.0%}): {each.description} {each.guidance}"
        )


def _topic(topic: StarterTopic, parts: Mapping[str, str]) -> str:
    cited = [
        f"> {each.label}\n>\n> "
        + cited_articles(each.label, parts[each.part]).replace("\n", "\n> ")
        for each in topic.passages
    ]
    return "\n\n".join([f"### {topic.title}", topic.question, *cited])


def review_text(material: StarterMaterial) -> str:
    """Everything to approve, in Portuguese, as Markdown."""
    check_topics(material)
    kit = material.kit
    sections = (
        ("Voz", _voice(material)),
        ("Exemplos de texto", iter(kit.writing_samples)),
        ("Frases fixas", _fixed(material.profile)),
        ("Carrossel de referência", _deck(kit)),
        ("Temas e o que a lei diz", (_topic(t, material.parts) for t in kit.topics)),
        ("Como a qualidade é avaliada", _quality(kit)),
    )
    body = [_section(title, lines) for title, lines in sections]
    heading = f"# {material.profile.display_name}: texto para aprovação"
    return "\n\n".join([heading, _INTRO, *body]) + "\n"


def review_hash(material: StarterMaterial) -> str:
    """What an approval of the current text must name."""
    digest = hashlib.sha256(review_text(material).encode(ENCODING_UTF8)).hexdigest()
    return _HASH.format(digest=digest)


def approval_state(material: StarterMaterial) -> ApprovalState:
    """Whether the current text is the one the company approved."""
    approval = material.kit.approval
    if approval is None:
        return ApprovalState.MISSING
    if approval.review_hash != review_hash(material):
        return ApprovalState.OUTDATED
    return ApprovalState.CURRENT


def check_approval_to_publish(
    profile: BusinessProfile, material: StarterMaterial | None
) -> None:
    """A profile with claim rules cannot publish yet.

    It needs the broker's registration and the company's approval of the current
    text. Even with both it is refused, because nothing checks the saved copy again
    after the final approval.
    """
    if not profile.publication.enabled or profile.gates.compliance == COMPLIANCE_NONE:
        return
    if profile.identity.broker_registration is None:
        raise BusinessProfileError(
            profile.key, _FIELD_REGISTRATION, ERR_NO_REGISTRATION
        )
    if material is None or approval_state(material) is not ApprovalState.CURRENT:
        raise BusinessProfileError(profile.key, _FIELD_PUBLICATION, ERR_NOT_APPROVED)
    raise BusinessProfileError(profile.key, _FIELD_PUBLICATION, ERR_NO_RECHECK)


__all__ = [
    "StarterMaterial",
    "approval_state",
    "check_approval_to_publish",
    "check_topics",
    "review_hash",
    "review_text",
]
