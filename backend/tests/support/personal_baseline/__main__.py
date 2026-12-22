"""Rewrite the committed personal baseline after an intended change."""

from __future__ import annotations

import asyncio

from tests.support.personal_baseline.store import capture, write

if __name__ == "__main__":
    write(asyncio.run(capture()))
