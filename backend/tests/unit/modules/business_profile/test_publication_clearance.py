"""Who may publish: the deployment's profile and the carousel's must both agree.

Gherkin: tests/features/profile_publication_guard_ae0658.feature
"""

from __future__ import annotations

import copy
import inspect
import subprocess
import sys
from collections.abc import Awaitable, Callable
from unittest.mock import MagicMock

import httpx
import pytest

from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.external.graph_write_guard import (
    ensure_graph_write_allowed,
)
from rag_backend.infrastructure.external.instagram_graph_error import (
    InstagramGraphError,
)
from rag_backend.infrastructure.external.meta_instagram_publisher import (
    MetaInstagramPublisher,
    MetaInstagramPublisherConfig,
)
from rag_backend.modules.autopilot.api.boost import post_boost_request
from rag_backend.modules.autopilot.api.repost import post_repost
from rag_backend.modules.autopilot.application.repost_tick_ports import (
    ContainerRequest,
)
from rag_backend.modules.autopilot.domain.exceptions import InstagramCallError
from rag_backend.modules.autopilot.infrastructure.graph_json import GraphJson
from rag_backend.modules.autopilot.infrastructure.meta_ads_errors import AdsCallError
from rag_backend.modules.autopilot.infrastructure.meta_ads_gateway import (
    MetaAdsGateway,
)
from rag_backend.modules.autopilot.infrastructure.meta_graph import (
    AdsConfig,
    GraphCall,
    GraphCaller,
)
from rag_backend.modules.autopilot.infrastructure.repost_graph import (
    GraphReelPublisher,
)
from rag_backend.modules.business_profile import (
    PublicationRefusedError,
    ensure_profile_can_publish,
    may_publish,
    stamp_deployed_profile,
)
from rag_backend.modules.business_profile.domain.snapshot import content_hash
from tests.support.insurance_deployment import insurance_project, serve_insurance
from tests.support.publication import set_publication

_REFUSED = "profile_publication_not_allowed"
_UNUSABLE = "carousel_profile_snapshot_unusable"


def _personal() -> CarouselProject:
    project = CarouselProject(topic="t", audience="a", niche="n")
    stamp_deployed_profile(project)
    return project


def _code(project: CarouselProject | None) -> str:
    assert not may_publish(project)
    with pytest.raises(PublicationRefusedError) as refused:
        ensure_profile_can_publish(project)
    return refused.value.code


# Scenario: Personal publishing is unchanged
def test_personal_carousels_are_cleared() -> None:
    for project in (
        None,
        _personal(),
        CarouselProject(topic="t", audience="a", niche="n"),
    ):
        ensure_profile_can_publish(project)
        assert may_publish(project)


# Scenario Outline: Insurance decks cannot be published
def test_an_insurance_carousel_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)
    assert _code(insurance_project()) == _REFUSED
    assert _code(None) == _REFUSED


# Scenario: Publication turned off after the deck was scheduled
def test_the_current_profile_may_withdraw_it(monkeypatch: pytest.MonkeyPatch) -> None:
    project = _personal()
    set_publication(monkeypatch, enabled=False)
    assert _code(project) == _REFUSED


# Scenario: The deck was created before its profile was cleared
def test_a_deck_from_before_the_clearance_stays_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    project = insurance_project()
    set_publication(monkeypatch, enabled=True, key="seguros-de-vida")
    assert _code(project) == _REFUSED
    ensure_profile_can_publish(insurance_project())


def _missing(project: CarouselProject) -> None:
    project.business_profile_snapshot = None


def _tampered(project: CarouselProject) -> None:
    assert project.business_profile_snapshot is not None
    project.business_profile_snapshot["profile"]["display_name"] = "Outro"


def _without_publication(project: CarouselProject) -> None:
    assert project.business_profile_snapshot is not None
    profile = copy.deepcopy(project.business_profile_snapshot["profile"])
    del profile["publication"]
    project.business_profile_snapshot = {
        "content_hash": content_hash(profile),
        "profile": profile,
    }


# Scenario: Unreadable snapshot
@pytest.mark.parametrize("spoil", [_missing, _tampered, _without_publication])
def test_an_unreadable_snapshot_is_refused(
    spoil: Callable[[CarouselProject], None],
) -> None:
    project = _personal()
    spoil(project)
    assert _code(project) == _UNUSABLE


def test_another_company_is_refused_with_its_own_code() -> None:
    foreign = CarouselProject(
        topic="t", audience="a", niche="n", business_profile_key="seguros-de-vida"
    )
    assert _code(foreign) == "carousel_profile_not_served_here"


def test_an_unknown_deployment_profile_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from rag_backend.infrastructure.config.settings import Settings
    from rag_backend.modules.business_profile import bootstrap

    settings = Settings(business_profile_key="nobody")
    monkeypatch.setattr(bootstrap, "get_settings", lambda: settings)
    assert _code(None) == _REFUSED


class _Token:
    async def get(self) -> str:
        return "token"


def _meta(sent: list[str]) -> tuple[MetaInstagramPublisherConfig, httpx.AsyncClient]:
    def answer(request: httpx.Request) -> httpx.Response:
        sent.append(request.method)
        return httpx.Response(200, json={"id": "1", "status_code": "FINISHED"})

    config = MetaInstagramPublisherConfig(
        ig_user_id="17", graph_base="https://graph.test", token_provider=_Token()
    )
    return config, httpx.AsyncClient(transport=httpx.MockTransport(answer))


def _ads() -> AdsConfig:
    return AdsConfig(
        enabled=True,
        token="t",
        app_secret="",
        account_id="1",
        page_id="2",
        ig_user_id="3",
        graph_base="https://graph.test",
    )


async def _ad(client: httpx.AsyncClient) -> object:
    call = GraphCall(call="campaign", path="/{account}/campaigns", params={})
    return await GraphCaller(_ads(), client).post(call)


# Scenario: Reels and ads of a deployment that is not cleared
@pytest.mark.parametrize("cleared", [True, False])
async def test_nothing_reaches_meta_unless_cleared(
    monkeypatch: pytest.MonkeyPatch, cleared: bool
) -> None:
    if not cleared:
        serve_insurance(monkeypatch)
    sent: list[str] = []
    config, client = _meta(sent)
    publisher = MetaInstagramPublisher(config, client)
    reels = GraphReelPublisher(GraphJson(config, client))
    reel = ContainerRequest(
        video_url="https://v.test/a.mp4",
        caption="c",
        cover_url=None,
        share_to_feed=True,
        collaborators=(),
    )
    urls = ["https://i.test/1.jpg", "https://i.test/2.jpg"]
    writes = [
        lambda: publisher.create_carousel_container("c", urls),
        lambda: publisher.create_story_container(urls[0]),
        lambda: publisher.media_publish("1"),
        lambda: reels.create(reel),
        lambda: reels.publish("1"),
        lambda: _ad(client),
    ]
    for write in writes:
        sent.clear()
        if cleared:
            await write()
            assert "POST" in sent
            continue
        with pytest.raises((
            InstagramGraphError,
            InstagramCallError,
            AdsCallError,
        )) as failed:
            await write()
        assert sent == []
        assert not getattr(failed.value, "transient", False)
        assert getattr(failed.value, "permanent", True)
        assert _REFUSED in str(failed.value) or failed.value.error_code == _REFUSED
    assert await publisher.container_status("1") == "FINISHED"
    await client.aclose()


# Scenario: A running ad can still be stopped
async def test_an_ad_can_be_paused_without_clearance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    sent: list[str] = []
    _, client = _meta(sent)
    await MetaAdsGateway(_ads(), client).pause("9")
    assert sent == ["POST"]
    await client.aclose()


# Scenario: Reels and ads of a deployment that is not cleared
@pytest.mark.parametrize("route", [post_boost_request, post_repost])
async def test_a_boost_or_repost_is_refused_before_it_is_stored(
    monkeypatch: pytest.MonkeyPatch, route: Callable[..., Awaitable[object]]
) -> None:
    serve_insurance(monkeypatch)
    bundle = MagicMock()
    with pytest.raises(PublicationRefusedError):
        await inspect.unwrap(route)(MagicMock(), bundle)
    assert bundle.mock_calls == []


def test_reads_of_the_account_stay_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)
    ensure_graph_write_allowed("GET")
    with pytest.raises(InstagramGraphError):
        ensure_graph_write_allowed("DELETE")


def test_the_module_can_be_the_first_import() -> None:
    subprocess.run(
        [sys.executable, "-c", "import rag_backend.modules.business_profile"],
        check=True,
        timeout=60,
    )
