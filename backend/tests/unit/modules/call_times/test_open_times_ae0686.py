"""Reading the open times of the configured Cal.com event.

Gherkin: tests/features/chat_call_times_ae0686.feature
"""

from __future__ import annotations

import asyncio
import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx
from structlog.testing import capture_logs

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.call_times import (
    CallTimes,
    CallTimesLookup,
    build_call_times_lookup,
    build_call_times_tool,
    scheduler_event,
)
from rag_backend.modules.call_times.infrastructure import calcom
from tests.support.call_times import SCHEDULER_URL, STARTS, fixed_lookup
from tests.support.insurance_deployment import INSURANCE_KEY

pytestmark = pytest.mark.unit

_API = "https://api.cal.com/v2/slots"
_SERVICES = ("sprint", "partner")
_REPO_ROOT = Path(__file__).resolve().parents[5]


def _settings(url: str = SCHEDULER_URL, profile: str = "") -> Settings:
    return Settings(
        _env_file=None,
        secret_key="s" * 32,
        anon_secret_key="a" * 32,
        scheduler_url=url,
        business_profile_key=profile,
    )


def _lookup() -> CallTimesLookup:
    lookup = build_call_times_lookup(_settings())
    assert lookup is not None
    return lookup


def _answer(*starts: str) -> httpx.Response:
    days: dict[str, list[dict[str, str]]] = {}
    for start in starts:
        days.setdefault(start[:10], []).append({"start": start})
    return httpx.Response(200, json={"status": "success", "data": days})


async def _call(lookup: CallTimesLookup, service: str = "sprint") -> object:
    tool = build_call_times_tool(lookup, _SERVICES)
    return await tool.ainvoke({
        "type": "tool_call",
        "id": "c1",
        "name": tool.name,
        "args": {"service": service},
    })


# Scenario: The request holds only public data
@respx.mock
async def test_the_request_holds_the_event_and_the_days_only() -> None:
    route = respx.get(_API).mock(return_value=_answer(*STARTS))
    assert await _lookup().times.starts() == STARTS
    request = route.calls.last.request
    params = dict(request.url.params)
    first = date.fromisoformat(params.pop("start"))
    assert abs(first - datetime.now(UTC).date()) <= timedelta(days=1)
    assert params.pop("end") == (first + timedelta(days=14)).isoformat()
    assert params == {"eventTypeSlug": "intro", "username": "someone"}
    assert request.method == "GET"
    assert request.content == b""
    assert request.headers["cal-api-version"] == "2024-09-04"
    assert set(request.headers) == {
        "accept",
        "accept-encoding",
        "cal-api-version",
        "connection",
        "host",
        "user-agent",
    }


# Scenario: A visitor asks for a call
@respx.mock
async def test_the_times_are_sorted_and_in_utc() -> None:
    respx.get(_API).mock(
        return_value=_answer("2026-12-29T09:00:00.000-03:00", STARTS[1], STARTS[0])
    )
    assert await _lookup().times.starts() == (*STARTS, "2026-12-29T12:00:00.000Z")


# Scenario: A visitor asks for a call
@respx.mock
async def test_the_number_of_times_is_limited() -> None:
    begin = datetime(2026, 12, 28, tzinfo=UTC)
    many = [(begin + timedelta(minutes=n)).isoformat() for n in range(150)]
    respx.get(_API).mock(return_value=_answer(*many))
    starts = await _lookup().times.starts()
    assert len(starts) == 100
    assert starts[-1] == "2026-12-28T01:39:00.000Z"


# Scenario: The open times are cached
@respx.mock
async def test_the_times_are_read_once_a_minute(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = [1000.0]
    monkeypatch.setattr(calcom.time, "monotonic", lambda: now[0])
    route = respx.get(_API).mock(return_value=_answer(*STARTS))
    times = _lookup().times
    assert await asyncio.gather(times.starts(), times.starts()) == [STARTS, STARTS]
    now[0] += 59
    await times.starts()
    assert route.call_count == 1
    now[0] += 1
    await times.starts()
    assert route.call_count == 2


# Scenario: Cal.com gives no times
@pytest.mark.parametrize(
    ("answer", "error"),
    [
        ({"side_effect": httpx.ConnectError("no route")}, "ConnectError"),
        ({"side_effect": httpx.ReadTimeout("late")}, "ReadTimeout"),
        ({"return_value": httpx.Response(404)}, "HTTPStatusError"),
        ({"return_value": httpx.Response(302)}, "HTTPStatusError"),
        ({"return_value": httpx.Response(200, text="<html>")}, "ValidationError"),
        ({"return_value": httpx.Response(200, json={})}, "ValidationError"),
        ({"return_value": _answer("2026-12-28T12:00:00")}, "ValidationError"),
    ],
)
@respx.mock
async def test_a_failure_gives_no_times_and_is_remembered(
    answer: dict[str, object], error: str
) -> None:
    route = respx.get(_API).mock(**answer)
    times = _lookup().times
    with capture_logs() as logs:
        assert await times.starts() == ()
        assert await times.starts() == ()
    assert route.call_count == 1
    assert logs == [
        {
            "event": "call_times_lookup_failed",
            "log_level": "warning",
            "error_type": error,
        }
    ]


# Scenario: Cal.com gives no times
@respx.mock
async def test_a_slow_answer_is_given_up(monkeypatch: pytest.MonkeyPatch) -> None:
    async def slow(_request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(5)
        return _answer(*STARTS)

    monkeypatch.setattr(calcom, "TIMEOUT_SECONDS", 0.01)
    respx.get(_API).mock(side_effect=slow)
    with capture_logs() as logs:
        assert await _lookup().times.starts() == ()
    assert logs[0]["error_type"] == "TimeoutError"


# Scenario: Cal.com gives no times
async def test_without_times_the_model_is_sent_to_the_booking_page() -> None:
    message = await _call(fixed_lookup(()))
    assert message.artifact is None
    assert "Give the visitor the link to the booking page" in message.content
    assert "Don't name any day or time" in message.content


# Scenario: The model never sees a time
async def test_the_model_is_told_only_that_the_times_are_shown() -> None:
    message = await _call(fixed_lookup())
    assert message.artifact == CallTimes(
        url=f"{SCHEDULER_URL}?service=sprint", starts=STARTS
    )
    assert "now shown to the visitor" in message.content
    assert not re.search(r"\d", message.content)


# Scenario: An unknown service
@pytest.mark.parametrize("service", ["unsure", "training", "x&slot=1", ""])
async def test_an_unknown_service_is_not_sure_yet(service: str) -> None:
    message = await _call(fixed_lookup(), service)
    assert message.artifact.url == f"{SCHEDULER_URL}?service=unsure"


# Scenario: A visitor asks for a call
def test_the_tool_names_the_services_and_books_nothing() -> None:
    tool = build_call_times_tool(fixed_lookup(), _SERVICES)
    assert tool.name == "show_call_times"
    assert "one of: sprint, partner, unsure." in tool.description
    assert "It books nothing" in tool.description


# Scenario: A visitor asks for a call
def test_the_link_keeps_the_options_of_the_configured_one() -> None:
    event = scheduler_event(f" {SCHEDULER_URL}/?duration=30&service=old ")
    assert event is not None
    assert (event.username, event.slug) == ("someone", "intro")
    assert event.link("sprint") == f"{SCHEDULER_URL}/?duration=30&service=sprint"


# Scenario: No scheduler link is configured
@pytest.mark.parametrize(
    "url",
    [
        "",
        "  ",
        "cal.com/someone/intro",
        "http://cal.com/someone/intro",
        "https://cal.com/someone",
        "https://cal.com//intro",
        "https://cal.com/team/someone/intro",
        "https://studio.cal.com/someone/intro",
        "https://user@cal.com/someone/intro",
        "https://calendly.com/someone/intro",
        "https://[cal.com/someone/intro",
    ],
)
def test_another_link_gives_no_lookup(url: str) -> None:
    assert build_call_times_lookup(_settings(url)) is None


# Scenario: No scheduler link is configured
def test_the_default_is_no_lookup() -> None:
    assert Settings.model_fields["scheduler_url"].default == ""


# Scenario: A company deployment
def test_a_company_deployment_has_no_lookup() -> None:
    assert build_call_times_lookup(_settings(profile=INSURANCE_KEY)) is None


# Scenario: No scheduler link is configured
def test_the_deploy_gives_the_backend_the_same_setting_as_the_site() -> None:
    compose = (_REPO_ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")
    backend = compose.split("\n  backend:\n")[1].split("\n  generation-worker:\n")[0]
    assert re.search(r"^      SCHEDULER_URL: \$\{SCHEDULER_URL:-\}$", backend, re.M)
    deploy = (_REPO_ROOT / ".github/workflows/deploy.yml").read_text(encoding="utf-8")
    assert "SCHEDULER_URL=${{ vars.SCHEDULER_URL }}" in deploy
