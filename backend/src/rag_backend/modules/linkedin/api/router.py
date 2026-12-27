"""Connect a LinkedIn profile, and publish a carousel on it.

The company is the one of the request or of the carousel. No body names one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.carousel_access import (
    get_carousel_project_for_workflow_user,
)
from rag_backend.api.dependencies.roles import EditorUser
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.domain.constants.rate_limits import RATE_LIMIT_CAROUSEL_PUBLISH
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session
from rag_backend.modules.business_profile import carousel_company_key, chosen_profile
from rag_backend.modules.linkedin.api.schemas import (
    ConnectionView,
    ConnectReturn,
    ConnectStart,
    LinkedInView,
    PostView,
    PublishBody,
)
from rag_backend.modules.linkedin.bootstrap import LinkedInSetup, linkedin_setup
from rag_backend.modules.linkedin.constants import (
    LINKEDIN_TAG,
    PATH_CAROUSEL_LINKEDIN,
    PATH_CONNECTION,
    PATH_CONNECTION_START,
    PostLanguage,
    Problem,
)
from rag_backend.modules.linkedin.domain.models import (
    Ask,
    LinkedInProblemError,
    Post,
    PostKey,
    Visitor,
)
from rag_backend.modules.linkedin.infrastructure.rows import UtcClock
from rag_backend.modules.linkedin.infrastructure.sender import linkedin_client

router = APIRouter(tags=[LINKEDIN_TAG])

Session = Annotated[AsyncSession, Depends(get_session)]

_REFUSED: dict[int | str, dict[str, object]] = {
    status.HTTP_409_CONFLICT: {"description": "One of the problems of LinkedIn"}
}


def _refusal(problem: Problem) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail=problem.value)


def get_setup() -> LinkedInSetup | None:
    """LinkedIn as this deployment may use it."""
    return linkedin_setup(get_settings())


Setup = Annotated[LinkedInSetup | None, Depends(get_setup)]


@dataclass(frozen=True)
class Caller:
    """One editor of the company the request works as."""

    setup: LinkedInSetup
    session: AsyncSession
    visitor: Visitor


def caller(setup: Setup, session: Session, user: EditorUser) -> Caller:
    """Refuse where LinkedIn is not set up."""
    if setup is None:
        raise _refusal(Problem.NOT_SET_UP)
    return Caller(setup, session, Visitor(str(user.id), chosen_profile().key))


@dataclass(frozen=True)
class CarouselCall:
    """One carousel the user may work on."""

    session: AsyncSession
    project_id: str
    visitor: Visitor

    async def shown(
        self, setup: LinkedInSetup | None, language: PostLanguage
    ) -> LinkedInView:
        """What the page shows now."""
        if setup is None:
            return LinkedInView(offered=False, post=PostView.of(Post()))
        desk = setup.desk(self.session)
        found = await desk.connections.read(self.visitor.company_key)
        now = UtcClock().now()
        post = await desk.posts.read(PostKey(self.project_id, language))
        return LinkedInView(
            offered=True,
            connection=None if found is None else ConnectionView.of(found, now),
            post=PostView.of(post),
        )


async def carousel_call(
    project_id: UUID, session: Session, user: EditorUser
) -> CarouselCall:
    """Refuse a carousel the user may not work on."""
    row = await get_carousel_project_for_workflow_user(session, project_id, user)
    visitor = Visitor(str(user.id), carousel_company_key(row))
    return CarouselCall(session, str(project_id), visitor)


Editor = Annotated[Caller, Depends(caller)]
Call = Annotated[CarouselCall, Depends(carousel_call)]


@dataclass(frozen=True)
class PostPress:
    """A person presses something about the post of one carousel."""

    setup: LinkedInSetup
    call: CarouselCall

    async def publish(self, body: PublishBody) -> LinkedInView:
        """Keep the post, then start it when it is for now."""
        key = PostKey(self.call.project_id, body.language)
        ask = Ask(
            key=key,
            company_key=self.call.visitor.company_key,
            user_id=self.call.visitor.user_id,
            at=body.at,
            looked=body.looked,
        )
        try:
            await self.setup.asks(self.call.session).ask(ask, body.text)
        except LinkedInProblemError as error:
            raise _refusal(error.problem) from None
        await self.call.session.commit()
        shown = await self.call.shown(self.setup, body.language)
        if body.at is None:
            self.setup.tasks().start(key)
        return shown

    async def cancel(self, language: PostLanguage) -> LinkedInView:
        """Take back a post that did not start."""
        key = PostKey(self.call.project_id, language)
        try:
            await self.setup.asks(self.call.session).cancel(key)
        except LinkedInProblemError as error:
            raise _refusal(error.problem) from None
        await self.call.session.commit()
        return await self.call.shown(self.setup, language)


def post_press(setup: Setup, call: Call) -> PostPress:
    """Refuse where LinkedIn is not set up."""
    if setup is None:
        raise _refusal(Problem.NOT_SET_UP)
    return PostPress(setup, call)


Press = Annotated[PostPress, Depends(post_press)]


@router.post(
    PATH_CONNECTION_START,
    summary="Where a person agrees to connect their LinkedIn profile",
    responses=_REFUSED,
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def start_connection(request: Request, editor: Editor) -> ConnectStart:
    """The address holds a secret that works once, for this person and company."""
    del request
    async with linkedin_client() as client:
        flow = editor.setup.connect(editor.session, client)
        address = await flow.start(editor.visitor)
    await editor.session.commit()
    return ConnectStart(address=address)


@router.put(
    PATH_CONNECTION,
    summary="Keep the connection of a person who came back from LinkedIn",
    responses=_REFUSED,
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def finish_connection(
    request: Request, body: ConnectReturn, editor: Editor
) -> ConnectionView:
    """The secret is used up before LinkedIn is asked, whatever it answers."""
    del request
    async with linkedin_client() as client:
        flow = editor.setup.connect(editor.session, client)
        try:
            await flow.came_back(editor.visitor, body.state)
            await editor.session.commit()
            connection = await flow.finish(editor.visitor, body.code)
        except LinkedInProblemError as error:
            raise _refusal(error.problem) from None
    await editor.session.commit()
    return ConnectionView.of(connection, UtcClock().now())


@router.delete(
    PATH_CONNECTION,
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Forget the connected LinkedIn profile",
    responses=_REFUSED,
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def forget_connection(request: Request, editor: Editor) -> Response:
    """The token is deleted here. A scheduled post will say that nobody is connected."""
    del request
    company_key = editor.visitor.company_key
    await editor.setup.connections(editor.session).forget(company_key)
    await editor.session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(PATH_CAROUSEL_LINKEDIN, summary="How a carousel stands on LinkedIn")
async def read_linkedin(
    call: Call, setup: Setup, language: PostLanguage = PostLanguage.PT
) -> LinkedInView:
    """The connection of the company, and the post in this language."""
    return await call.shown(setup, language)


@router.post(
    PATH_CAROUSEL_LINKEDIN,
    summary="Publish a carousel on LinkedIn, now or at a time",
    responses=_REFUSED,
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def publish_on_linkedin(
    request: Request, body: PublishBody, press: Press
) -> LinkedInView:
    """The post is kept first and sent after, so a second press finds it."""
    del request
    return await press.publish(body)


@router.delete(
    PATH_CAROUSEL_LINKEDIN,
    summary="Take back a scheduled post",
    responses=_REFUSED,
)
@limiter.limit(RATE_LIMIT_CAROUSEL_PUBLISH)
async def cancel_on_linkedin(
    request: Request, language: PostLanguage, press: Press
) -> LinkedInView:
    """Refused once the post started."""
    del request
    return await press.cancel(language)


__all__ = ["router"]
