"""Preview the photos and the scenes of the next automatic covers.

Usage, where the backend runs (one ``--topic`` per cover)::

    python -m rag_backend.scripts.cover_preview \\
        --project <carousel id> --topic "First topic" --topic "Second topic"

The carousel gives the owner, the company and the language; without ``--topic``
its own title is used. For each topic it prints the photo ids and the direction,
as if the covers before it had been generated. Only the text model is called:
nothing is stored and no image is asked for.

``--generate`` asks the Grok Bot for each cover instead, one at a time and
under the usual caps. The covers are offered in the carousel's cover picker and
slide 1 does not change.

The database models are imported before the editorial module: on its own that
module starts the autopilot/editorial import cycle and fails.
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Sequence

import rag_backend.infrastructure.database.models  # noqa: F401  # integrity-ok: must load before the editorial module
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import attach_db, close_db
from rag_backend.modules.editorial.infrastructure import cover_preview


async def _run(args: argparse.Namespace) -> None:
    attach_db(get_settings().database_url)
    make = (
        cover_preview.generate_samples
        if args.generate
        else cover_preview.preview_covers
    )
    try:
        for preview in await make(args.project, args.topic):
            print(preview.text())
    finally:
        await close_db()


def main(argv: Sequence[str] | None = None) -> None:
    """Parse the arguments and print the covers."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--project", required=True, help="carousel id")
    parser.add_argument(
        "--topic", action="append", default=[], help="one cover each (repeatable)"
    )
    parser.add_argument(
        "--generate", action="store_true", help="ask for the real covers"
    )
    asyncio.run(_run(parser.parse_args(argv)))


if __name__ == "__main__":
    main()


__all__ = ["main"]
