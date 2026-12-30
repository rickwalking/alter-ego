"""Topics, photos, looks and stand-ins for the found covers (ADR-0043)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from uuid import UUID, uuid4

from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.domain.models.slide_look import PhotoCredit
from rag_backend.modules.autopilot.domain.cover_offer import CoverOffer
from rag_backend.modules.autopilot.domain.found_cover import (
    CoverSubject,
    KeywordSet,
    Link,
    Look,
    Medium,
    People,
    PhotoFound,
)
from rag_backend.modules.autopilot.domain.found_cover_state import FoundCover
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TopicCandidate,
)

OWNER = "00000000-0000-4000-8000-000000000813"
CHIP = KeywordSet(pt="placa de vídeo", en="GPU")
RACKS = KeywordSet(pt="sala de servidores", en="server room")
CREDIT = PhotoCredit(
    author="Ana Reis",
    licence="CC BY 4.0",
    page="https://commons.wikimedia.org/wiki/File:Acme.jpg",
)
SUBJECT = CoverSubject(
    topic_id="t-1",
    owner_id=OWNER,
    title="Acme lança o modelo Falcão 2",
    angle="O que muda para quem programa",
    brief="A presidente Joana Prado mostrou o modelo.",
)


def topic(mode: str | None = "news_analysis", **changes: object) -> TopicCandidate:
    """An accepted topic about a made up company."""
    made = TopicCandidate(
        candidate_id=uuid4(),
        title=SUBJECT.title,
        angle=SUBJECT.angle,
        why_viral="w",
        audience="devs",
        niche="ai",
        brief=SUBJECT.brief,
        sources=("https://news.example/acme",),
        score=80,
        signal_hash=uuid4().hex,
        status="accepted",
        content_mode=mode,
    )
    return replace(made, **changes)


def run_of(
    candidate: TopicCandidate,
    state: AutopilotRunState = AutopilotRunState.QUEUED,
    project: str | None = None,
) -> AutopilotRun:
    """A run of ``candidate``."""
    return AutopilotRun(
        run_id=uuid4(),
        topic_candidate_id=candidate.candidate_id,
        carousel_project_id=project,
        state=state,
        state_reason=None,
        publish_attempts=0,
        telegram_message_ids=(),
        ig_container_id=None,
        ig_post_id=None,
        ig_permalink=None,
    )


def look(number: int = 1, **changes: object) -> Look:
    """A photo that may be the cover, unless ``changes`` say otherwise."""
    fine = Look(
        number=number,
        shows="the head office",
        medium=Medium.PHOTO,
        people=People.NONE,
        faces=0,
        link=Link.SAME,
        cover=8,
    )
    return replace(fine, **changes)


def photo_name(name: str, source: str = "commons") -> PhotoFound:
    """One photo of a library."""
    return PhotoFound(source=source, title=name)


def cover(kind: str = "photo", photo: PhotoCredit | None = None) -> SlideCover:
    """A stored cover of ``kind``; a photo has a credit."""
    credit = photo or (CREDIT if kind == "photo" else None)
    said = "news.example" if kind == "screenshot" else ""
    return SlideCover(
        asset_id=uuid4(),
        kind=kind,
        staged_path="assets/c/x.webp",
        credit=said,
        photo=credit,
    )


@dataclass
class Bot:
    """The GrokBot offers of a run."""

    sent: SlideCover | None = None

    async def offer(self, run: AutopilotRun) -> CoverOffer | None:
        if self.sent is None:
            return None
        return CoverOffer(
            kind=self.sent.kind,
            credit=self.sent.credit,
            chosen=run.cover_chosen,
            pov=True,
            photo_path="/c.webp",
        )

    async def chosen_cover(self, run: AutopilotRun) -> SlideCover | None:
        return self.sent if run.cover_chosen else None

    async def offered_cover(self, run: AutopilotRun) -> SlideCover | None:
        del run
        return self.sent


@dataclass
class Memory:
    """Keeps what each topic knows."""

    known: dict[UUID, FoundCover] = field(default_factory=dict)
    lately: frozenset[PhotoFound] = frozenset()

    async def get(self, topic_id: UUID) -> FoundCover:
        return self.known.get(topic_id, FoundCover(topic_id=topic_id))

    async def shown_lately(self) -> frozenset[PhotoFound]:
        return self.lately

    async def save(self, found: FoundCover) -> None:
        self.known[found.topic_id] = found


@dataclass
class Finding:
    """Finds the same photos every time and counts the searches."""

    photos: tuple[PhotoFound, ...] = ()
    subjects: list[CoverSubject] = field(default_factory=list)

    async def find(self, subject: CoverSubject) -> tuple[PhotoFound, ...]:
        self.subjects.append(subject)
        return self.photos


@dataclass
class Studio:
    """Makes a cover of any photo that is not ``gone``."""

    gone: Sequence[str] = ()
    own: SlideCover | None = None
    taken: dict[str, SlideCover] = field(default_factory=dict)
    drawn: list[SlideCover] = field(default_factory=list)

    async def take(self, photo: PhotoFound, owner_id: str) -> SlideCover | None:
        assert owner_id == OWNER
        if photo.title in self.gone:
            return None
        return self.taken.setdefault(photo.title, cover())

    async def draw(self, subject: CoverSubject) -> SlideCover:
        assert subject.owner_id == OWNER
        self.drawn.append(cover("designed"))
        return self.drawn[-1]

    async def own_photo(self, owner_id: str) -> SlideCover | None:
        del owner_id
        return self.own


@dataclass
class Slide:
    """What slide 1 of every carousel shows."""

    shows: SlideCover | None = None

    async def cover_of(self, project_id: str) -> SlideCover | None:
        del project_id
        return self.shows


@dataclass
class Topics:
    """Knows one topic."""

    topic: TopicCandidate

    async def get_topic(self, candidate_id: UUID) -> TopicCandidate | None:
        return self.topic if candidate_id == self.topic.candidate_id else None

    async def add_topic(self, candidate: TopicCandidate) -> None:
        self.topic = candidate
