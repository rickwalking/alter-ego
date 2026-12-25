"""The chat tool that shows open call times without telling the model any of them."""

from __future__ import annotations

from dataclasses import dataclass

from langchain_core.tools import BaseTool, tool

from rag_backend.modules.call_times.constants import (
    RESULT_NONE,
    RESULT_SHOWN,
    SERVICE_UNSURE,
    TOOL_DESCRIPTION,
    TOOL_NAME,
)
from rag_backend.modules.call_times.domain.models import CallTimes, SchedulerEvent
from rag_backend.modules.call_times.domain.ports import OpenTimes


@dataclass(frozen=True)
class CallTimesLookup:
    """The scheduler event and the reader of its open times."""

    event: SchedulerEvent
    times: OpenTimes

    async def offer(self, service: str) -> CallTimes | None:
        """The open times with the link of ``service``, ``None`` without any."""
        starts = await self.times.starts()
        if not starts:
            return None
        return CallTimes(url=self.event.link(service), starts=starts)


def build_call_times_tool(
    lookup: CallTimesLookup, services: tuple[str, ...]
) -> BaseTool:
    """The tool for one chat turn.

    The times leave it as the message's artifact, which goes to the visitor and
    never to the model. A service that is not one of ``services`` becomes "not
    sure yet", so the model cannot put a text of its own into the link.
    """
    known = (*services, SERVICE_UNSURE)

    @tool(
        TOOL_NAME,
        description=TOOL_DESCRIPTION.format(services=", ".join(known)),
        response_format="content_and_artifact",
    )
    async def _show_call_times(
        service: str = SERVICE_UNSURE,
    ) -> tuple[str, CallTimes | None]:
        offer = await lookup.offer(service if service in known else SERVICE_UNSURE)
        return (RESULT_NONE if offer is None else RESULT_SHOWN), offer

    return _show_call_times
