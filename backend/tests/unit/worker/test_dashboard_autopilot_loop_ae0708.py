"""The loop that lets the dashboard's autopilot decide waiting steps.

Feature: backend/tests/features/dashboard_autopilot_ae0708.feature
"""

from __future__ import annotations

import asyncio
from typing import cast

import pytest

from rag_backend.modules.dashboard_autopilot import DashboardAutopilotConfig
from rag_backend.worker import periodic


@pytest.mark.asyncio
async def test_a_broken_pass_does_not_end_the_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stop = asyncio.Event()
    passes: list[DashboardAutopilotConfig] = []

    async def one_pass(config: DashboardAutopilotConfig) -> None:
        passes.append(config)
        if len(passes) == 1:
            raise RuntimeError("database down")
        stop.set()

    monkeypatch.setattr(periodic, "dashboard_autopilot_pass", one_pass)
    monkeypatch.setattr(periodic, "SCAN_INTERVAL_SECONDS", 0)
    config = cast("DashboardAutopilotConfig", object())
    async with asyncio.timeout(5):
        await periodic.run_dashboard_autopilot(config, lambda: stop)
    assert passes == [config, config]
