"""Request and response bodies of the slide editor."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from rag_backend.api.schemas.carousel import FilesState
from rag_backend.application.services.carousel_template.icon_registry import (
    render_lucide_icon,
)
from rag_backend.domain.models.slide_look import SlideLook, clean_look
from rag_backend.domain.slide_fonts import FAMILIES, font_address
from rag_backend.domain.slide_icons import ICON_NAMES
from rag_backend.domain.text_sizes import MAX_SIZE_STEP, MIN_SIZE_STEP
from rag_backend.modules.slide_editor.public import (
    MAX_LIST_POINTS,
    MAX_TEXTS_PER_LANGUAGE,
    TEXT_MAX_CHARS,
    DraftToken,
    DraftVersion,
    EditorStage,
    PictureState,
    SlideIssue,
    SlideWork,
    VersionKind,
)

MAX_SLIDES_IN_A_SAVE = 20

Language = Literal["pt", "en"]
TextPath = Annotated[str, StringConstraints(max_length=64)]
SlideText = Annotated[str, StringConstraints(max_length=TEXT_MAX_CHARS)]
SizeStep = Annotated[int, Field(ge=MIN_SIZE_STEP, le=MAX_SIZE_STEP)]
Texts = Annotated[dict[TextPath, SlideText], Field(max_length=MAX_TEXTS_PER_LANGUAGE)]
ListName = Annotated[str, StringConstraints(max_length=20)]
IconName = Annotated[str, StringConstraints(max_length=24)]
Points = Annotated[list[IconName], Field(max_length=MAX_LIST_POINTS)]
Sizes = Annotated[dict[TextPath, SizeStep], Field(max_length=MAX_TEXTS_PER_LANGUAGE)]


class SlideWorkBody(BaseModel):
    """One slide as a person left it.

    A text left out keeps what is saved. ``sizes`` names every text that is not at its
    own size. ``look`` left out keeps what is saved; an empty one is the template's own.
    ``lists`` has the icon of each point, "" for none; left out, the points stay.
    """

    model_config = ConfigDict(extra="forbid")

    index: int
    texts: dict[Language, Texts] = Field(default_factory=dict)
    sizes: dict[Language, Sizes] = Field(default_factory=dict)
    approved: bool = False
    look: SlideLook | None = None
    lists: dict[ListName, Points] | None = None

    def to_work(self) -> SlideWork:
        """The slide in the editor's own terms."""
        texts = {str(language): each for language, each in self.texts.items()}
        sizes = {str(language): each for language, each in self.sizes.items()}
        look = None
        if self.look is not None:
            look = clean_look(self.look.model_dump()) or {}
        lists = None
        if self.lists is not None:
            lists = {name: tuple(icons) for name, icons in self.lists.items()}
        return SlideWork(self.index, texts, sizes, self.approved, look, lists)


class DraftTokenBody(BaseModel):
    """The draft the page has open, as the last answer named it."""

    model_config = ConfigDict(extra="forbid")

    revision: int = Field(ge=0)
    based_on: str = Field(max_length=32)

    def to_token(self) -> DraftToken:
        """The token in the editor's own terms."""
        return DraftToken(self.revision, self.based_on)


class SaveSlidesRequest(DraftTokenBody):
    """The slides to save; one left out stays as it is saved."""

    slides: list[SlideWorkBody] = Field(max_length=MAX_SLIDES_IN_A_SAVE)


class TextLimitResponse(BaseModel):
    """How long one text may be, from the contract the validator uses."""

    max_characters: int
    max_lines: int | None = None
    max_words: int | None = None
    min_words: int | None = None


class SlideIssueResponse(BaseModel):
    """Something a check found; ``field`` is the text's path when it is known."""

    code: str
    message: str
    slide_index: int | None
    locale: str | None
    field: str | None
    blocking: bool

    @classmethod
    def of(cls, issue: SlideIssue) -> Self:
        """The response for ``issue``."""
        return cls(
            code=issue.code,
            message=issue.message,
            slide_index=issue.slide_index,
            locale=issue.locale,
            field=issue.field,
            blocking=issue.blocking,
        )


class SlideWorkResponse(BaseModel):
    """The texts, size steps, approval, look and points of one slide."""

    index: int
    texts: dict[str, dict[str, str]]
    sizes: dict[str, dict[str, int]]
    approved: bool
    look: SlideLook
    lists: dict[str, list[str]]

    @staticmethod
    def values(slide: SlideWork) -> dict[str, object]:
        """The fields of ``slide``."""
        return {
            "index": slide.index,
            "texts": _plain(slide.texts),
            "sizes": _plain(slide.sizes),
            "approved": slide.approved,
            "look": dict(slide.look or {}),
            "lists": {name: list(each) for name, each in (slide.lists or {}).items()},
        }

    @classmethod
    def of(cls, slide: SlideWork) -> Self:
        """The response for ``slide``."""
        return cls.model_validate(cls.values(slide))


def _plain(by_language: Mapping[str, Mapping[str, object]]) -> dict[str, object]:
    return {language: dict(each) for language, each in by_language.items()}


class EditorSlideResponse(SlideWorkResponse):
    """One slide with what its texts may hold.

    ``changed`` tells that it differs from the carousel's own slide. ``published`` are
    the texts that must stay, by path; empty while they may change.
    """

    slide_type: str
    changed: bool
    published: dict[str, str]
    limits: dict[str, dict[str, TextLimitResponse]]


class LowVoiceSlide(BaseModel):
    """A slide whose text sounds too little like the persona, from 0 to 100."""

    slide_index: int
    score: int


class SlidePicturesResponse(BaseModel):
    """Where the pictures are before the final review.

    ``reason`` names the check that holds them and ``detail`` what it found.
    ``low_voice`` names the slides when it was the voice score.
    """

    state: PictureState
    reason: str | None = None
    detail: str = ""
    low_voice: list[LowVoiceSlide] = Field(default_factory=list)


class FontResponse(BaseModel):
    """A family to choose; ``address`` is the stylesheet that loads it."""

    name: str
    lightest: int
    heaviest: int
    italic: bool
    address: str

    @classmethod
    def offered(cls) -> list[Self]:
        """Every family, in the order it is shown."""
        return [
            cls(
                name=name,
                lightest=family.lightest,
                heaviest=family.heaviest,
                italic=family.italic,
                address=font_address(name),
            )
            for name, family in FAMILIES.items()
        ]


class IconResponse(BaseModel):
    """An icon to give a point; ``drawing`` is an image of it."""

    name: str
    drawing: str

    @classmethod
    def offered(cls) -> list[Self]:
        """Every icon, by name."""
        return [
            cls(name=name, drawing=render_lucide_icon(name))
            for name in sorted(ICON_NAMES)
        ]


class SignatureResponse(BaseModel):
    """Who signs the last slide when nobody wrote anything else on it.

    ``website`` is null on a template that draws none.
    """

    name: str
    handle: str
    website: str | None
    photo: bool


class SlideEditorResponse(BaseModel):
    """The slides open in the editor and what can be done with them.

    ``changed`` tells whether they differ from the carousel's own slides, and
    ``files_pending`` that saved slides still wait to be made into files; ``files`` says
    what they are at once the slides are finished. ``running``
    tells that the slides are being written and cannot be changed; ``pictures`` is empty
    once the final files exist. ``texts_final`` tells that the carousel is public and
    its scored texts must stay, and ``on_instagram`` that new files do not change the
    post that is already there.
    """

    revision: int
    based_on: str
    saved_at: datetime | None
    title: str
    stage: EditorStage
    languages: list[str]
    running: bool
    pictures: SlidePicturesResponse | None = None
    changed: bool
    files_pending: bool
    files: FilesState | None
    texts_final: bool
    on_instagram: bool
    fonts: list[FontResponse]
    icons: list[IconResponse]
    signature: SignatureResponse
    slides: list[EditorSlideResponse]
    issues: list[SlideIssueResponse]


class SlideDrawingResponse(BaseModel):
    """A page with every slide drawn as in the final files.

    ``slide_selector`` finds the slides in it, in order. The page is meant for a frame
    of ``page_width`` by ``page_height`` without scripts. ``without_picture`` names the
    slides whose picture is not made, ``without_own_picture`` those with none under the
    one somebody chose. Without ``backgrounds`` a slide has
    no picture, shade, label or letter weight to change. ``palette`` are the colours of
    the template.
    """

    revision: int
    page: str
    slide_selector: str
    page_width: int
    page_height: int
    without_picture: list[int] = Field(default_factory=list)
    without_own_picture: list[int] = Field(default_factory=list)
    backgrounds: bool = True
    palette: list[str] = Field(default_factory=list)


class SlideVersionResponse(BaseModel):
    """One kept version."""

    number: int
    kind: VersionKind
    saved_at: datetime
    saved_by: str | None

    @classmethod
    def of(cls, version: DraftVersion) -> Self:
        """The response for ``version``."""
        return cls(
            number=version.number,
            kind=version.kind,
            saved_at=version.saved_at,
            saved_by=version.saved_by_name,
        )


class SlideVersionSlidesResponse(SlideVersionResponse):
    """One kept version with its slides, on the slides there are now."""

    slides: list[SlideWorkResponse]


class FinishSlidesResponse(BaseModel):
    """What finishing did: new files, or the review goes on."""

    outcome: Literal["files_made", "approval_needed", "review_continues"]


class StartPicturesResponse(BaseModel):
    """The pictures start, or the voice of the edited texts is judged first."""

    outcome: Literal["started", "checking_voice"]


class SlideEditorRefusal(BaseModel):
    """Why a request was refused, with what the checks found."""

    code: str
    slide_index: int | None = None
    issues: list[SlideIssueResponse] = Field(default_factory=list)


class SlideEditorRefusalResponse(BaseModel):
    """The body of a refused request."""

    detail: SlideEditorRefusal


__all__ = [
    "DraftTokenBody",
    "EditorSlideResponse",
    "FinishSlidesResponse",
    "FontResponse",
    "IconResponse",
    "Language",
    "SaveSlidesRequest",
    "SignatureResponse",
    "SlideDrawingResponse",
    "SlideEditorRefusal",
    "SlideEditorRefusalResponse",
    "SlideEditorResponse",
    "SlideIssueResponse",
    "SlidePicturesResponse",
    "SlideVersionResponse",
    "SlideVersionSlidesResponse",
    "SlideWorkResponse",
    "StartPicturesResponse",
    "TextLimitResponse",
]
