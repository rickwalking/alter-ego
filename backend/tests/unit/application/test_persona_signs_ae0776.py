"""A carousel is signed by its persona, never by the owner of the studio.

Gherkin: tests/features/persona_signs_ae0776.feature
"""

from __future__ import annotations

import base64
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from PIL import Image

from rag_backend.application.services.carousel.creator_asset_validation import (
    CreatorAssetValidationError,
)
from rag_backend.application.services.carousel.editorial_distribution_pack import _sign
from rag_backend.application.services.carousel.final_review_avatar import has_avatar
from rag_backend.application.services.carousel_template.identity import (
    closing_line,
    signed_copy,
    signed_otherwise,
    slide_identity,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.application.services.linkedin_post_generator import (
    LINKEDIN_MAX_CHARS,
    LinkedInPostGenerator,
)
from rag_backend.application.services.persona_photo import persona_photo
from rag_backend.application.services.writing_style_profile import VoiceSample
from rag_backend.domain.models.author_identity import (
    AuthorIdentity,
    author_identity,
    with_byline,
    with_handle,
)
from rag_backend.domain.models.slide_look import PhotoCredit, Signature
from rag_backend.modules.slide_editor.application.closing import missing_signature
from rag_backend.modules.slide_editor.application.pictures import (
    NewPicture,
    keep_picture,
    refuse_gone_pictures,
)
from rag_backend.modules.slide_editor.public import (
    CarouselSource,
    EditorDeck,
    EditorRefusalError,
    Painter,
    SlideWork,
    accept,
    following_signature,
    open_deck,
    refuse_held,
    slide_issues,
)
from tests.support.identity_scan import find_identity
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project, slide_rows

pytestmark = pytest.mark.unit

PHOTO = "data:image/jpeg;base64,QUJD"
ANA = {
    "name": "Ana Prado",
    "handle": "@anaprado",
    "website": "anaprado.com",
    "photo": PHOTO,
    "closing": {
        "pt": {"follow": "Vem com {handle}."},
        "en": {"follow": "Join {handle}."},
    },
}
RUI = {"name": "Rui Neto", "handle": "ruineto"}
CLOSING = {"pt": "Vem com @anaprado.", "en": "Join @anaprado."}


@pytest.fixture(autouse=True)
def _companies(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)


def _deck(
    identity: dict[str, object] | None, company: str | None = None, **fields: object
) -> EditorDeck:
    project = new_project(company, author_identity=identity, **fields)
    project.status = "completed"
    return open_deck(CarouselSource(project, slide_rows(project), {}))


def _last(slides: tuple[SlideWork, ...]) -> SlideWork:
    return slides[-1]


def _page(deck: EditorDeck, slides: tuple[SlideWork, ...], language: str) -> str:
    return Painter(deck, bootstrap_strategies()).final_page(slides, language)


def _closing_part(page: str) -> str:
    return page[page.rindex("<section") :] if "<section" in page else page


def _signed(deck: EditorDeck, signature: dict[str, object]) -> tuple[SlideWork, ...]:
    """The slides after the last one was signed otherwise."""
    before = tuple(replace(each, approved=False) for each in deck.current.slides)
    sent = SlideWork(_last(before).index, {}, look={"signature": signature})
    return following_signature(before, accept(before, [sent]), deck.project)


# Scenario: The last slide shows the persona and nothing of the studio
@pytest.mark.parametrize("language", ["pt", "en"])
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_each_persona_signs_its_own_carousel(
    company: str | None, language: str
) -> None:
    ana, rui = _deck(ANA, company), _deck(RUI, company)
    of_ana = _page(ana, ana.current.slides, language)
    of_rui = _page(rui, rui.current.slides, language)
    for page in (of_ana, of_rui):
        assert find_identity(page) == []
        assert "segurosteste" not in page
    assert "Ana Prado" in of_ana
    assert "@anaprado" in of_ana
    assert f'src="{PHOTO}"' in of_ana
    assert CLOSING[language] in of_ana
    assert "Rui Neto" in of_rui
    assert "@ruineto" in of_rui
    assert "Ana" not in of_rui
    if company is None:
        assert "anaprado.com" in of_ana


# Scenario: The last slide shows the persona and nothing of the studio
@pytest.mark.parametrize("language", ["pt", "en"])
def test_preview_and_final_page_say_the_same(language: str) -> None:
    deck = _deck(ANA)
    drawing = Painter(deck, bootstrap_strategies()).drawing(
        deck.current.slides, language, "/files/"
    )
    assert (
        _last(deck.current.slides).texts[language]["closing_line"]
        == (CLOSING[language])
    )
    for shown in ("Ana Prado", "@anaprado", "anaprado.com", PHOTO, CLOSING[language]):
        assert shown in drawing.page


# Scenario: What a persona does not have is left out and said in the editor
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
def test_a_persona_without_an_identity_signs_nothing(company: str | None) -> None:
    deck = _deck({}, company)
    page = _page(deck, deck.current.slides, "pt")
    assert find_identity(page) == []
    assert "@" not in _closing_part(page).split("<style")[0]
    assert 'class="closing-name"' not in page
    assert 'class="closing-handle"' not in page
    codes = {each.code for each in slide_issues(deck, deck.current.slides)}
    assert {"signature_name_missing", "signature_handle_missing"} <= codes
    own = tuple(replace(each, approved=False) for each in deck.current.slides)
    refuse_held(deck, own, {_last(own).index})


def test_nothing_is_missing_once_a_person_wrote_or_emptied_it() -> None:
    deck = _deck({})
    slides = _signed(deck, {"name": "Ana", "handle": ""})
    assert missing_signature(_last(slides), deck.project) == ()
    studio = _deck(None)
    assert missing_signature(_last(studio.current.slides), studio.project) == ()


# Scenario: The studio's own persona signs as before
# Scenario: The studio's own persona changes only what it filled in
def test_the_studios_persona_fills_in_with_the_studio() -> None:
    before = slide_identity(new_project(None))
    own = {"handle": "outro", "owns_studio": True}
    now = slide_identity(new_project(None, author_identity=own))
    assert now == replace(before, handle="outro", closing={})
    assert before.name == "Pedro Marins"
    assert "@outro" in now.cta_sentence("follow", "pt")


# Scenario: The signature of one carousel is changed in the editor
@pytest.mark.parametrize("company", [None, TEST_COMPANY])
@pytest.mark.parametrize("identity", [None, RUI])
def test_the_signature_of_one_carousel(
    company: str | None, identity: dict[str, object] | None
) -> None:
    deck = _deck(identity, company)
    photo = f"{'a' * 32}.jpg"
    slides = _signed(deck, {"name": "Bia & Leo", "handle": "bialeo", "photo": photo})
    for language in ("pt", "en"):
        page = _page(deck, slides, language)
        assert "Bia &amp; Leo" in page
        assert "@bialeo" in page
        assert f"images/chosen/{photo}" in page
        assert "@bialeo" in _last(slides).texts[language]["closing_line"]
    drawn = _page(deck, _signed(deck, {"photo": "none"}), "pt")
    assert "<img" not in _closing_part(drawn)


# Scenario: A sentence a person wrote stays
def test_a_written_sentence_stays() -> None:
    deck = _deck(RUI)
    own = {"pt": {"closing_line": "Fala comigo."}, "en": {"closing_line": "Talk."}}
    index = _last(deck.current.slides).index
    before = accept(
        [replace(each, approved=False) for each in deck.current.slides],
        [SlideWork(index, own)],
    )
    sent = SlideWork(index, {}, look={"signature": {"handle": "bia"}})
    slides = following_signature(before, accept(before, [sent]), deck.project)
    assert _last(slides).texts["pt"]["closing_line"] == "Fala comigo."


# Scenario: The sentence follows a handle that is still being typed
@pytest.mark.parametrize("line", ["Vem com @anaprado.", "Vem com @b."])
def test_a_sentence_sent_with_an_earlier_handle_follows(line: str) -> None:
    deck = _deck(ANA)
    before = _signed(deck, {"handle": "bi"})
    index = _last(before).index
    sent = SlideWork(
        index,
        {"pt": {"closing_line": line}},
        look={"signature": {"handle": "bia.leal"}},
    )
    slides = following_signature(before, accept(before, [sent]), deck.project)
    assert _last(slides).texts["pt"]["closing_line"] == "Vem com @bia.leal."
    assert _last(slides).texts["en"]["closing_line"] == "Join @bia.leal."


def test_a_slide_that_is_new_or_the_same_is_left_alone() -> None:
    deck = _deck(RUI)
    slides = deck.current.slides
    assert following_signature(slides[:-1], slides, deck.project) == slides


# Scenario: A photo that is gone or needs a credit is refused as a signature
def test_a_photo_that_may_not_sign_is_refused(tmp_path: Path) -> None:
    (tmp_path / "images").mkdir()
    project = new_project(None, output_dir=str(tmp_path))
    credit = PhotoCredit(
        author="Ana", licence="CC BY 4.0", page="https://commons.wikimedia.org/wiki/A"
    )
    own = keep_picture(project, NewPicture(b"own", ".jpg"))
    theirs = keep_picture(project, NewPicture(b"theirs", ".jpg", credit))

    def _save(photo: str, before: str | None = None) -> None:
        was = {"signature": {"photo": before}} if before else None
        now = {"signature": {"photo": photo}}
        refuse_gone_pictures(
            project, [SlideWork(7, {}, look=was)], [SlideWork(7, {}, look=now)]
        )

    _save(own)
    _save("none")
    gone = f"{'b' * 32}.jpg"
    _save(gone, before=gone)
    with pytest.raises(EditorRefusalError) as refused:
        _save(gone)
    assert (refused.value.code, refused.value.slide_index) == ("picture_gone", 7)
    with pytest.raises(EditorRefusalError) as refused:
        _save(theirs)
    assert refused.value.code == "photo_not_free"


# Scenario: The caption, the post and the article are signed by the persona
def test_the_texts_are_signed_once_each() -> None:
    project = new_project(None, author_identity=ANA)
    project.caption = "Uma legenda.\n\n#IA #seguros"
    project.blog_markdown = "# Texto"
    project.blog_translations = {"pt": "# Texto", "en": "# Text"}
    project.linkedin_post_pt = "Um post."
    project.linkedin_post_en = "A post."
    _sign(project, [])
    line = "Ana Prado · @anaprado · anaprado.com"
    assert project.caption == f"Uma legenda.\n\nPor {line}\n\n#IA #seguros"
    assert project.blog_markdown == f"# Texto\n\nPor {line}"
    assert project.blog_translations["en"] == f"# Text\n\nBy {line}"
    assert project.linkedin_post_pt == f"Um post.\n\nPor {line}"
    assert project.linkedin_post_en == f"A post.\n\nBy {line}"


# Scenario: The texts follow a signature changed in the editor
def test_the_texts_follow_the_signature_of_the_last_slide() -> None:
    project = new_project(None, author_identity=ANA)
    project.caption = "Uma legenda.\n\n#IA"
    project.linkedin_post_en = "A post."
    look = {"signature": {"name": "Ana P.", "website": ""}}
    _sign(project, [{"look": None}, {"look": look}])
    assert project.caption == "Uma legenda.\n\nPor Ana P. · @anaprado\n\n#IA"

    first, other = Signature(name="Ana P.", website=""), Signature(handle="ana")
    project.linkedin_post_pt = "Um post que eu assinei."
    assert signed_otherwise(project, first, other) is True
    line = "Ana Prado · @ana · anaprado.com"
    assert project.caption == f"Uma legenda.\n\nPor {line}\n\n#IA"
    assert project.linkedin_post_en == f"A post.\n\nBy {line}"
    assert project.linkedin_post_pt == "Um post que eu assinei."
    assert signed_otherwise(project, other, Signature(handle="@ana")) is False

    nobody = Signature(name="", handle="", website="")
    assert signed_otherwise(project, other, nobody) is True
    assert project.caption == "Uma legenda.\n\n#IA"
    assert signed_otherwise(project, nobody, None) is True
    assert "Por Ana Prado · @anaprado" in str(project.caption)


@pytest.mark.parametrize("identity", [None, {**ANA, "owns_studio": True}])
def test_the_studios_own_texts_stay(identity: dict[str, object] | None) -> None:
    project = new_project(None, author_identity=identity)
    assert signed_copy(project, "Uma legenda.", "pt") == "Uma legenda."
    assert signed_otherwise(project, None, Signature(name="Outra")) is False


# Scenario: The caption, the post and the article are signed by the persona
@pytest.mark.parametrize(("identity", "asked"), [(ANA, 0), (None, 1)])
async def test_a_post_of_a_persona_does_not_copy_the_owner(
    identity: dict[str, object] | None, asked: int
) -> None:
    project = new_project(None, author_identity=identity)
    project.blog_markdown = "Texto"
    llm, style = AsyncMock(), AsyncMock()
    llm.generate.return_value = "x" * (LINKEDIN_MAX_CHARS + 50)
    style.get_samples.return_value = [VoiceSample("https://a.example", "pt", "Do dono")]
    post = await LinkedInPostGenerator(llm, style).generate(project, "pt")
    prompt = llm.generate.call_args.kwargs["messages"][0]["content"]
    assert style.get_samples.await_count == asked
    assert ("Do dono" in prompt) is bool(asked)
    assert post.char_count == LINKEDIN_MAX_CHARS - (0 if asked else 200)


# Scenario: Final review does not wait for a photo the persona does not have
def test_a_persona_without_a_photo_is_not_held() -> None:
    assert has_avatar(new_project(None, author_identity={}))


def test_a_stored_identity_that_cannot_be_read_never_becomes_the_studio() -> None:
    assert author_identity(None) is None
    assert author_identity({"name": 5}) == AuthorIdentity()
    assert author_identity({"name": "Ana", "later": 1}) == AuthorIdentity(name="Ana")
    assert AuthorIdentity(closing={"pt": {"send": ""}}).is_empty
    assert not AuthorIdentity(closing={"pt": {"send": "Mande"}}).is_empty


@pytest.mark.parametrize(
    ("sentence", "handle", "wanted", "said"),
    [
        ("Siga {handle}", "ana", ("follow", "pt"), "Siga @ana"),
        ("Siga {handle}", "", ("follow", "pt"), "Siga para ver os próximos."),
        ("Siga {handle}", "@", ("follow", "en"), "Follow for the next ones."),
        ("", "ana", (None, "pt"), "Siga @ana para ver os próximos."),
        ("", "@ana", ("follow", "en"), "Follow @ana for the next ones."),
        ("", "ana", ("send", "pt"), "Mande para quem precisa ler isto."),
        ("", "", ("comment", "en"), "Tell me what you think in the comments."),
        ("Comente {x}", "", ("comment", "pt"), "Comente {x}"),
    ],
)
def test_a_sentence_names_the_handle_or_nobody(
    sentence: str, handle: str, wanted: tuple[str | None, str], said: str
) -> None:
    assert with_handle(sentence, handle, wanted) == said


def test_a_byline_goes_before_the_hashtags_only() -> None:
    assert with_byline("Fim #1 aqui", ["Ana", ""], "pt") == "Fim #1 aqui\n\nPor Ana"
    assert with_byline("#IA", ["Ana"], "en") == "By Ana\n\n#IA"
    assert with_byline("Texto", ["", ""], "pt") == "Texto"
    assert with_byline(" ", ["Ana"], "pt") == " "


def test_the_drawing_says_what_the_slide_was_signed_with() -> None:
    project = new_project(None, author_identity=RUI)
    look = {"signature": {"handle": "bia"}}
    assert "@bia" in closing_line({"look": look}, project, "pt")
    project.signature = Signature(handle="leo", website="", photo="none")
    now = slide_identity(project)
    assert (now.name, now.handle, now.website, now.avatar_src) == (
        "Rui Neto",
        "leo",
        None,
        None,
    )


def _sent(image: Image.Image, kind: str) -> str:
    written = BytesIO()
    image.save(written, kind)
    body = base64.b64encode(written.getvalue()).decode()
    return f"data:image/{kind.lower()};base64,{body}"


# Scenario: The persona page stores how it signs
@pytest.mark.parametrize(
    ("image", "kind"),
    [
        (Image.new("RGB", (900, 500), "red"), "JPEG"),
        (Image.new("RGBA", (700, 700), (0, 0, 0, 0)), "PNG"),
    ],
)
def test_a_photo_is_kept_small_and_square(image: Image.Image, kind: str) -> None:
    kept = persona_photo(_sent(image, kind))
    assert AuthorIdentity(photo=kept).photo == kept
    with Image.open(BytesIO(base64.b64decode(kept.split(",")[1]))) as photo:
        assert (photo.size, photo.mode, photo.format) == ((320, 320), "RGB", "JPEG")
        corner = photo.getpixel((0, 0))
    assert corner[0] > 200


# Scenario: A photo that is no picture is refused
@pytest.mark.parametrize("body", ["%%%", "QUJD"])
def test_what_is_no_picture_is_refused(body: str) -> None:
    with pytest.raises(CreatorAssetValidationError):
        persona_photo(f"data:image/png;base64,{body}")
