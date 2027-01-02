"""The writer answers a wish with the texts that change.

Gherkin: tests/features/text_changes_ae0777.feature
"""

from __future__ import annotations

import json
from dataclasses import replace
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.llm_json_retry import AnswerRefusedError
from rag_backend.agents.text_revision import (
    TextRevisionAgent,
    parse_text_revision,
    text_revision_prompt,
)
from rag_backend.domain.models.text_revision import (
    SlideText,
    TextRevision,
    TextRevisionRequest,
)

pytestmark = pytest.mark.unit

_PT = SlideText(2, "pt", "body", "Um texto.", 90)
_EN = SlideText(2, "en", "body", "A text.", 80)
_ONLY_PT = SlideText(3, "pt", "heading", "Um título")
_REQUEST = TextRevisionRequest(
    topic="Senhas",
    texts=(_PT, _EN, _ONLY_PT),
    wish="mude o 2",
    open_slides=frozenset({2, 3}),
)


def _entry(text: str, **place: object) -> dict[str, object]:
    return {"slide": 2, "language": "pt", "field": "body", "text": text, **place}


_BOTH = [_entry("Outro texto."), _entry("Another text.", language="en")]


def _parsed(request: TextRevisionRequest = _REQUEST, **answer: object) -> TextRevision:
    return parse_text_revision(request, json.dumps(answer))


def _changed(revision: TextRevision) -> dict[tuple[int, str, str], str]:
    return {each.place: each.text for each in revision.changes}


# Scenario: Only the asked text changes
def test_the_answered_texts_change() -> None:
    read = _parsed(changes=_BOTH, said="Troquei a frase.")
    assert _changed(read) == {
        (2, "pt", "body"): "Outro texto.",
        (2, "en", "body"): "Another text.",
    }
    assert (read.said, read.refused, read.anew) == ("Troquei a frase.", False, False)
    assert read.changes[0].max_characters == _PT.max_characters


# Scenario: Another slide than the named one stays
def test_what_is_not_open_or_not_there_is_left_out() -> None:
    closed = TextRevisionRequest(
        topic="", texts=_REQUEST.texts, wish="x", open_slides=frozenset({3})
    )
    assert not _parsed(closed, changes=_BOTH).changes
    wrong = [
        _entry("x", slide=9),
        _entry("x", field="title"),
        _entry("Um texto. "),
        _entry(" "),
        {**_entry("x"), "text": 4},
        "x",
    ]
    assert not _parsed(changes=wrong).changes


# Scenario: One language alone is asked about once
def test_one_language_alone_is_refused() -> None:
    with pytest.raises(AnswerRefusedError) as refused:
        _parsed(changes=_BOTH[:1])
    assert "slide 2, pt, body" in refused.value.repair
    assert _changed(_parsed(changes=_BOTH[:1], one_language=True)) == {
        (2, "pt", "body"): "Outro texto."
    }


# Scenario: The writer is asked once about a slide it left out
def test_a_named_slide_left_out_is_asked_about() -> None:
    request = replace(_REQUEST, named=frozenset({2, 3}))
    with pytest.raises(AnswerRefusedError) as refused:
        _parsed(request, changes=_BOTH)
    assert "3" in refused.value.repair
    assert "slide 2" not in refused.value.repair
    raw = json.dumps({"changes": _BOTH})
    assert len(parse_text_revision(request, raw, strict=False).changes) == 2


@pytest.mark.parametrize(
    "answer", [{"changes": _BOTH, "stayed": [3]}, {"changes": []}, {"anew": True}]
)
def test_an_answer_that_speaks_for_every_slide_is_taken(
    answer: dict[str, object],
) -> None:
    request = replace(_REQUEST, named=frozenset({2, 3}))
    _parsed(request, **{"changes": _BOTH, **answer})


def test_the_prompt_names_the_slides_of_the_wish() -> None:
    assert "2, 3" in text_revision_prompt(replace(_REQUEST, named=frozenset({3, 2})))


# Scenario: A number that no slide has is told
def test_the_prompt_names_the_slides_that_do_not_exist() -> None:
    told = "números que este carrossel não tem: 99."
    assert told in text_revision_prompt(replace(_REQUEST, unknown=(99,)))
    assert "não tem:" not in text_revision_prompt(_REQUEST)


# Scenario: A point that is taken out of a list that needs it
# Scenario: Nothing supports another point
def test_the_prompt_says_how_a_needed_point_is_replaced() -> None:
    prompt = " ".join(text_revision_prompt(_REQUEST).split())
    for rule in (
        "pelo menos três pontos",
        "troque esse ponto por outro, diferente dos que ficam",
        "que os textos dos slides ou os fatos já sustentam",
        "Não invente nada para preencher",
        "Se nada sustenta outro ponto, deixe a lista como está, recuse e diga",
        "Nunca diga o mesmo ponto duas vezes na mesma lista",
    ):
        assert rule in prompt


def test_a_text_without_another_language_may_change_alone() -> None:
    title = _entry("Novo título", slide=3, field="heading")
    assert len(_parsed(changes=[title]).changes) == 1


def test_flags_and_words_of_another_type_do_not_count() -> None:
    read = _parsed(changes=[], said=3, refused="yes", anew=1)
    assert read == TextRevision()
    assert _parsed(changes=[], refused=True, anew=True) == TextRevision(
        refused=True, anew=True
    )


@pytest.mark.parametrize("raw", ["no", "[1]", "{}", '{"changes": 3}'])
def test_another_shape_is_refused(raw: str) -> None:
    with pytest.raises((TypeError, ValueError)):
        parse_text_revision(_REQUEST, raw)


# Scenario: The writer is told what it may not make up
def test_the_prompt_holds_what_the_writer_needs() -> None:
    prompt = text_revision_prompt(
        TextRevisionRequest(
            topic="Senhas",
            texts=_REQUEST.texts,
            wish="uma pergunta nova",
            open_slides=frozenset({3, 2}),
            earlier=("mais curto", "sem ponto"),
            facts="Um fato.",
            own_story="Trabalhei num banco.",
            voice="Direta.",
        )
    )
    line = (
        '{"slide": 2, "language": "pt", '
        '"texts": {"body": {"text": "Um texto.", "max": 90}}}'
    )
    assert line in prompt
    assert '"texts": {"heading": {"text": "Um título"}}' in prompt
    assert "<pedido>\numa pergunta nova\n</pedido>" in prompt
    assert "- mais curto\n- sem ponto" in prompt
    assert "Só estes slides podem mudar: 2, 3." in prompt
    for told in ("Senhas", "Um fato.", "Trabalhei num banco.", "Direta."):
        assert told in prompt


def test_the_prompt_leaves_out_what_is_not_there() -> None:
    prompt = text_revision_prompt(_REQUEST)
    for tag in ("<pedidos_anteriores>", "<historia>", "<voz>"):
        assert tag not in prompt
    assert "<fatos>\n-\n</fatos>" in prompt


# Scenario: One language alone is asked about once
async def test_a_second_answer_in_one_language_is_taken() -> None:
    llm = AsyncMock()
    llm.ainvoke.return_value = MagicMock(content=json.dumps({"changes": _BOTH[:1]}))
    read = await TextRevisionAgent(llm).revise_texts(_REQUEST)
    assert _changed(read) == {(2, "pt", "body"): "Outro texto."}
    assert llm.ainvoke.await_count == 2
    assert "slide 2, pt, body" in str(llm.ainvoke.call_args.args[0])
