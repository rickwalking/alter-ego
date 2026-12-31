"""Whether a finished carousel could be approved now, without approving it.

The website asks the same before it takes an approval. Inside the run a refusal would
only mark the carousel as failed, so it is asked here, before anything is written.
"""

from __future__ import annotations

from rag_backend.domain.constants.carousel_workflow import (
    ERR_RESUME_ALREADY_IN_PROGRESS,
    PHASE_FINAL_REVIEW,
    PHASE_STATUS_IN_PROGRESS,
)
from rag_backend.modules.editorial.infrastructure.carousel_automation_run import (
    AutomationRun,
    ensure_row_approvable,
    row_facts,
)


async def ensure_final_approvable(run: AutomationRun) -> None:
    """Raise what an approval of the final review would be refused for; write nothing.

    ``ValueError`` carries the refusal's code; a missing avatar is a
    ``MissingAvatarError``. A carousel at another step passes: its own approval checks
    it. So does a text without scores yet, which the approval itself scores.
    """
    from rag_backend.application.services.carousel.final_review_avatar import (
        ReviewDecision,
        ensure_final_review_avatar,
    )
    from rag_backend.application.services.carousel.final_review_claims import (
        ensure_final_review_claims,
    )
    from rag_backend.application.services.carousel.final_review_scores import (
        ensure_final_review_scores,
    )

    facts = await row_facts(run.session, run.project_id)
    if facts.phase_status == PHASE_STATUS_IN_PROGRESS:
        raise ValueError(ERR_RESUME_ALREADY_IN_PROGRESS)
    ensure_row_approvable(facts)
    if facts.current_phase != PHASE_FINAL_REVIEW:
        return
    decision = ReviewDecision(run.project_id, run.action, facts.current_phase)
    await ensure_final_review_avatar(run.session, decision)
    state = await run.engine.get_workflow_state(run.project_id) or {}
    await ensure_final_review_claims(run.session, decision, state)
    await ensure_final_review_scores(run.session, decision, state)


__all__ = ["ensure_final_approvable"]
