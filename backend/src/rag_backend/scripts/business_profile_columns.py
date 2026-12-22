"""One-shot: add the business profile columns to ``carousel_projects`` on prod.

Usage (in the freshly built backend image, Postgres up, app stack down):
    python -m rag_backend.scripts.business_profile_columns --apply --verify
    python -m rag_backend.scripts.business_profile_columns --verify

Exit codes: 0 ok, 1 ``--verify`` found a column missing on the existing table,
2 usage error. Safe to re-run.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncEngine

from rag_backend.infrastructure.database.business_profile_columns import (
    add_columns,
    check_columns,
    describe,
)
from rag_backend.scripts.cli_support import ApplyVerifyScript, apply_verify_main

EXIT_OK = 0
EXIT_VERIFY_FAILED = 1


async def run_modes(engine: AsyncEngine, args: argparse.Namespace) -> int:
    """Apply then verify, as asked; only ``--verify`` can fail the exit code."""
    if args.apply:
        print(describe(await add_columns(engine)))
    if not args.verify:
        return EXIT_OK
    checked = await check_columns(engine)
    print(describe(checked))
    return EXIT_VERIFY_FAILED if checked.missing else EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    """Parse flags, run on an own engine, return the process exit code."""
    script = ApplyVerifyScript("business_profile_columns", __doc__, run_modes)
    return apply_verify_main(script, argv)


if __name__ == "__main__":
    sys.exit(main())
