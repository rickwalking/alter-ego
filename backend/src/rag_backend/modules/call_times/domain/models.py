"""The scheduler event and the open times shown to a visitor."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import SplitResult, parse_qsl, urlencode, urlsplit

from rag_backend.modules.call_times.constants import (
    SCHEDULER_HOST,
    SCHEDULER_SCHEME,
    SERVICE_PARAM,
)


@dataclass(frozen=True)
class CallTimes:
    """Open times (UTC, ISO 8601) and the scheduler link they belong to."""

    url: str
    starts: tuple[str, ...]


@dataclass(frozen=True)
class SchedulerEvent:
    """The public page of one Cal.com event of one user."""

    username: str
    slug: str
    address: SplitResult

    def link(self, service: str) -> str:
        """The page of the event with the service filled in."""
        kept = [
            pair for pair in parse_qsl(self.address.query) if pair[0] != SERVICE_PARAM
        ]
        query = urlencode([*kept, (SERVICE_PARAM, service)])
        return self.address._replace(query=query).geturl()


def scheduler_event(setting: str) -> SchedulerEvent | None:
    """The event of ``https://cal.com/<user>/<event>``, ``None`` for anything else.

    A team or an organization has another form of address and is not looked up;
    the site still links to it.
    """
    try:
        address = urlsplit(setting.strip())
    except ValueError:
        return None
    if (address.scheme, address.netloc) != (SCHEDULER_SCHEME, SCHEDULER_HOST):
        return None
    match address.path.strip("/").split("/"):
        case [username, slug] if username and slug:
            return SchedulerEvent(username=username, slug=slug, address=address)
        case _:
            return None
