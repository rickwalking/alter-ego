"""Composition root of the open call times."""

from __future__ import annotations

from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import serves_personal_profile
from rag_backend.modules.call_times.application.chat_tool import CallTimesLookup
from rag_backend.modules.call_times.domain.models import scheduler_event
from rag_backend.modules.call_times.infrastructure.calcom import CalcomOpenTimes


def build_call_times_lookup(settings: Settings) -> CallTimesLookup | None:
    """The lookup of the configured event.

    ``None``, and so no request ever, when no Cal.com event is configured or the
    deployment serves a company: the times are the site owner's.
    """
    event = scheduler_event(settings.scheduler_url)
    if event is None or not serves_personal_profile(settings):
        return None
    return CallTimesLookup(event=event, times=CalcomOpenTimes(event))
