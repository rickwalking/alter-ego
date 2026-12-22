"""The starter kit of the profile this deployment serves.

``review`` prints the text the insurance company reads and approves, as Markdown, then
the hash an approval must name (on stderr, so the text can be redirected to a file).
``seed`` stores the persona and the rubric. A row that exists is never changed, so it
can run on every deploy.

To record an approval, write the role, the date and the hash under ``approval`` in the
kit's YAML file. Any later change to the text makes that approval outdated.

Usage (in the backend container, or from ``backend/`` with ``uv run``):
    python -m rag_backend.scripts.profile_starter_kit review > para-aprovar.md
    python -m rag_backend.scripts.profile_starter_kit seed
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from rag_backend.infrastructure.database.config import close_db, get_session_maker
from rag_backend.modules.business_profile import (
    BusinessProfileError,
    approval_state,
    deployed_starter_material,
    review_hash,
    review_text,
    seed_starter_kit,
)

_COMMAND_REVIEW = "review"
_COMMAND_SEED = "seed"


def _review() -> None:
    material = deployed_starter_material()
    sys.stdout.write(review_text(material))
    print(f"approval: {approval_state(material)}", file=sys.stderr)
    print(f"review_hash: {review_hash(material)}", file=sys.stderr)


async def _seed() -> None:
    try:
        async with get_session_maker()() as session:
            report = await seed_starter_kit(session)
            await session.commit()
    finally:
        await close_db()
    print(f"persona: {report.persona}")
    print(f"rubric: {report.rubric}")
    if not report.rubric_is_default:
        print("rubric: another rubric is the default for new carousels")


async def main(argv: list[str]) -> int:
    """Run one command; 1 when the deployed profile has no usable kit."""
    parser = argparse.ArgumentParser(description="Starter kit of the deployed profile")
    parser.add_argument("command", choices=(_COMMAND_REVIEW, _COMMAND_SEED))
    command = parser.parse_args(argv).command
    try:
        if command == _COMMAND_REVIEW:
            _review()
        else:
            await _seed()
    except BusinessProfileError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
