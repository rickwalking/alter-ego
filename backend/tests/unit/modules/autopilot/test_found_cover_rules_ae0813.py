"""Which runs find a cover, which photo may be one, and what the review says.

Gherkin: tests/features/found_covers_ae0813.feature
"""

from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

import pytest

from rag_backend.modules.autopilot.domain.found_cover import (
    Link,
    Medium,
    People,
    are_plain_words,
    best_first,
    finds_cover,
    may_be_cover,
)
from rag_backend.modules.autopilot.domain.found_cover_offer import (
    FoundCoverOffer,
    is_offered,
    parse_found_cover_tap,
    with_found_cover,
    with_found_cover_rows,
)
from rag_backend.modules.autopilot.domain.found_cover_state import (
    CoverChoice,
    FoundCover,
)
from rag_backend.modules.autopilot.domain.messages import InlineKeyboard
from tests.support.found_covers import CHIP, CREDIT, SUBJECT, cover, look, photo_name

pytestmark = pytest.mark.unit
OFFER = FoundCoverOffer(
    kind="photo", photo=CREDIT, source="", other_photo=True, own_photo=True
)


# Scenario Outline: Which topics get a found cover
@pytest.mark.parametrize(
    ("mode", "asked", "gets"),
    [
        ("news_analysis", False, True),
        (None, False, True),
        ("pov_news", False, True),
        ("pov", True, True),
        ("pov", False, False),
    ],
)
def test_who_gets_a_found_cover(mode: str | None, *, asked: bool, gets: bool) -> None:
    assert finds_cover(mode, (CHIP,) if asked else ()) is gets


@pytest.mark.parametrize(
    "words",
    ["GPU", "data center", "sala de servidores", "Google's office", "AT&T Inc."],
)
def test_plain_words_may_be_searched(words: str) -> None:
    assert are_plain_words(words)


@pytest.mark.parametrize(
    "words",
    [
        "https://example.com",
        "   ",
        'intitle:"x"',
        "a\nb",
        "-GPU",
        "<b>x</b>",
        "chip OR (x)",
    ],
)
def test_anything_else_is_refused(words: str) -> None:
    assert not are_plain_words(words)


# Scenario Outline: A photo the rules refuse
@pytest.mark.parametrize(
    "changes",
    [
        {"medium": Medium.DRAWING},
        {"medium": Medium.SCREEN},
        {"medium": Medium.TEXT},
        {"link": Link.LOOSE},
        {"link": Link.NONE},
        {"people": People.PRIVATE, "faces": 1},
        {"people": People.PRIVATE},
        {"people": People.NAMED, "faces": 1, "who": "Rui Outro"},
        {"people": People.NAMED, "faces": 1, "who": ""},
        {"people": People.NAMED, "faces": 2, "who": "Joana Prado"},
        {"people": People.NAMED, "who": "Joana Prado"},
        {"people": People.FAR, "faces": 1},
        {"faces": 1},
        {"others": ("Acme", "Outra Empresa")},
        {"problem": "another year"},
        {"cover": 5},
    ],
)
def test_a_photo_that_may_not_be_the_cover(changes: dict[str, object]) -> None:
    assert not may_be_cover(look(**changes), SUBJECT)


# Scenario: A person the news is about may be on the cover
@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"cover": 6, "link": Link.KIND, "people": People.FAR},
        {"people": People.NAMED, "faces": 1, "who": "JOANA PRADO"},
        {"others": ("falcao 2",)},
    ],
)
def test_a_photo_that_may_be_the_cover(changes: dict[str, object]) -> None:
    assert may_be_cover(look(**changes), SUBJECT)


# Scenario: A photo of the news itself comes before one of its kind
def test_the_news_itself_comes_first() -> None:
    looks = (
        look(1, link=Link.KIND, cover=10),
        look(2, cover=7),
        look(3, cover=9),
        look(4, medium=Medium.DRAWING),
    )
    assert [each.number for each in best_first(looks, SUBJECT)] == [3, 2, 1]


# Scenario: The number of changes is limited
def test_a_photo_is_offered_while_one_is_left() -> None:
    shown = cover()
    many = tuple(photo_name(f"{n}") for n in range(9))
    state = FoundCover(topic_id=uuid4(), searched=True, photos=many, photo=shown)
    assert state.offers_photo(shown)
    assert replace(state, switches=2).offers_photo(shown)
    assert not replace(state, switches=3).offers_photo(shown)
    assert not replace(state, photos=many[:1]).offers_photo(shown)
    assert replace(state, switches=3).offers_photo(cover("designed"))


def test_a_photo_is_offered_while_nobody_searched() -> None:
    state = FoundCover(topic_id=uuid4())
    assert state.offers_photo(cover("screenshot"))
    assert not replace(state, searched=True).offers_photo(cover("screenshot"))


def test_the_next_photo_only_replaces_the_one_on_the_slide() -> None:
    shown = cover()
    state = FoundCover(
        topic_id=uuid4(),
        searched=True,
        photos=(photo_name("a"), photo_name("b")),
        photo=shown,
    )
    after = state.with_other_photo(shown)
    assert (after.shown, after.switches, after.photo) == (1, 1, None)
    back = state.with_other_photo(cover("designed"))
    assert (back.shown, back.switches, back.photo) == (0, 0, shown)
    assert back.choice is CoverChoice.PHOTO
    assert state.with_other_photo(None).photo == shown


# Scenario: The review names the cover and its credit
def test_the_review_names_the_photo() -> None:
    said = with_found_cover("Legenda", OFFER)
    assert said.startswith("Legenda\n\n🖼️ Capa: foto de Ana Reis · CC BY 4.0")
    assert CREDIT.page in said
    assert "Direitos" not in said


# Scenario: The review of a company carries the note on rights
@pytest.mark.parametrize("kind", ["photo", "screenshot"])
def test_a_company_reads_the_note_on_rights(kind: str) -> None:
    photo = CREDIT if kind == "photo" else None
    offer = replace(OFFER, kind=kind, photo=photo, for_company=True)
    said = with_found_cover("", offer)
    assert "⚠️ Direitos" in said
    assert "Ao aprovar, você confirma" in said


def test_a_cover_without_a_photo_says_what_it_is() -> None:
    drawn = replace(OFFER, kind="designed", photo=None, for_company=True)
    assert "Capa desenhada, sem pessoas" in with_found_cover("", drawn)
    assert "Direitos" not in with_found_cover("", drawn)
    sent = replace(OFFER, kind="screenshot", photo=None, source="news.example")
    assert "print da fonte (news.example)" in with_found_cover("", sent)
    own = replace(OFFER, kind="ai_image", photo=None)
    assert "Capa escolhida por você" in with_found_cover("", own)
    assert with_found_cover("Legenda", None) == "Legenda"


def _buttons(offer: FoundCoverOffer | None) -> list[str]:
    keyboard = with_found_cover_rows(InlineKeyboard(rows=()), uuid4(), offer)
    return [button.text for row in keyboard.rows for button in row]


# Scenario: No button for a photo the person does not have
def test_the_buttons_follow_what_is_possible() -> None:
    assert _buttons(OFFER) == ["🔎 Outra foto", "🎨 Capa desenhada", "📸 Minha foto"]
    assert _buttons(replace(OFFER, own_photo=False)) == [
        "🔎 Outra foto",
        "🎨 Capa desenhada",
    ]
    drawn = replace(OFFER, kind="designed", photo=None, own_photo=False)
    assert _buttons(drawn) == ["🔎 Usar uma foto livre"]
    assert _buttons(replace(drawn, other_photo=False)) == []
    assert _buttons(None) == []


def test_a_tap_names_the_run_and_the_choice() -> None:
    run_id = uuid4()
    keyboard = with_found_cover_rows(InlineKeyboard(rows=()), run_id, OFFER)
    taps = [parse_found_cover_tap(row[0].callback_data) for row in keyboard.rows]
    assert [tap.choice for tap in taps if tap] == list(CoverChoice)
    assert {tap.run_id for tap in taps if tap} == {run_id}
    assert parse_found_cover_tap(f"ap:cv:{run_id}") is None
    assert parse_found_cover_tap(f"ap:fp:{run_id}x") is None
    assert not is_offered(replace(OFFER, kind="designed"), CoverChoice.DESIGNED)
