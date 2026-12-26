"""The generation worker settings.

A mixin of ``Settings``, split out to keep ``settings.py`` under 400 lines.
``GENERATION_WORKER_CONCURRENCY`` is how many carousels generate at a time, never two
of one company and never two automatic ones. The worker's own DB pool, counted per
place, stays small so the web pool is never starved.
The drain and busy files are how a deploy pauses the worker and sees it idle.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings

DEFAULT_WORKER_CONCURRENCY = 1
DEFAULT_WORKER_DB_POOL_SIZE = 3
DEFAULT_WORKER_DB_MAX_OVERFLOW = 2
DEFAULT_WORKER_DB_SHARED = 5
ALIVE_FILE_NAME = "generation-worker.alive"
DEFAULT_WORKER_ALIVE_FILE = str(Path(tempfile.gettempdir()) / ALIVE_FILE_NAME)
DRAIN_FILE_NAME = "generation-worker.drain"
BUSY_FILE_NAME = "generation-worker.busy"
DEFAULT_WORKER_DRAIN_FILE = str(Path(tempfile.gettempdir()) / DRAIN_FILE_NAME)
DEFAULT_WORKER_BUSY_FILE = str(Path(tempfile.gettempdir()) / BUSY_FILE_NAME)


class GenerationQueueSettings(BaseSettings):
    """Concurrency and resources of the generation worker."""

    generation_worker_concurrency: int = Field(
        default=DEFAULT_WORKER_CONCURRENCY,
        ge=1,
        validation_alias=AliasChoices(
            "GENERATION_WORKER_CONCURRENCY", "generation_worker_concurrency"
        ),
    )
    generation_worker_db_pool_size: int = Field(
        default=DEFAULT_WORKER_DB_POOL_SIZE,
        ge=1,
        validation_alias=AliasChoices(
            "GENERATION_WORKER_DB_POOL_SIZE", "generation_worker_db_pool_size"
        ),
    )
    generation_worker_db_max_overflow: int = Field(
        default=DEFAULT_WORKER_DB_MAX_OVERFLOW,
        ge=0,
        validation_alias=AliasChoices(
            "GENERATION_WORKER_DB_MAX_OVERFLOW", "generation_worker_db_max_overflow"
        ),
    )
    generation_worker_db_shared: int = Field(
        default=DEFAULT_WORKER_DB_SHARED,
        ge=0,
        validation_alias=AliasChoices(
            "GENERATION_WORKER_DB_SHARED", "generation_worker_db_shared"
        ),
    )
    generation_worker_alive_file: str = Field(
        default=DEFAULT_WORKER_ALIVE_FILE,
        validation_alias=AliasChoices(
            "GENERATION_WORKER_ALIVE_FILE", "generation_worker_alive_file"
        ),
    )
    generation_worker_drain_file: str = Field(
        default=DEFAULT_WORKER_DRAIN_FILE,
        validation_alias=AliasChoices(
            "GENERATION_WORKER_DRAIN_FILE", "generation_worker_drain_file"
        ),
    )
    generation_worker_busy_file: str = Field(
        default=DEFAULT_WORKER_BUSY_FILE,
        validation_alias=AliasChoices(
            "GENERATION_WORKER_BUSY_FILE", "generation_worker_busy_file"
        ),
    )


__all__ = ["GenerationQueueSettings"]
