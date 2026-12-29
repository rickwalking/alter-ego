"""Carousel editorial workflow API routes (AI-004, UI-016 backend).

Thin HTTP/SSE adapters. Each endpoint parses + access-checks the
request at the edge, resolves the editorial workflow ENGINE through the
module-level ``build_editorial_workflow_service`` seam (kept module-level so the
safety-net stub still overrides it), delegates the engine orchestration +
the workflow-owned commit to the editorial :class:`EditorialWorkflowHandlers`
(via the editorial facade), and maps the result to the response. The routes no
longer import the carousel ORM, never resolve the global container, and never
call ``db.commit()`` directly — the WO writes commit through the single
write owner via the platform Unit of Work, inside the handlers.

The LangGraph checkpoint identifiers (``thread_id == project_id``), the
``CarouselWorkflowState`` schema, and the interrupt payloads are unchanged: the
handlers WRAP the existing engine built here, they do not replace it.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.api.constants import MEDIA_TYPE_STREAM
from rag_backend.api.dependencies.carousel_access import (
    get_carousel_project_for_user,
    get_carousel_project_for_workflow_user,
)
from rag_backend.api.dependencies.database import get_db
from rag_backend.api.dependencies.editorial import get_editorial_workflow_handlers
from rag_backend.api.dependencies.feature_flags import RequireEditorialWorkflow
from rag_backend.api.dependencies.reviewers import validate_reviewer_user
from rag_backend.api.dependencies.roles import EditorUser, UserModel
from rag_backend.api.middleware.rate_limiting import limiter
from rag_backend.api.routes.carousels.editorial_workflow_routes_layouts import (
    apply_checklist_slides,
    with_checklist_slides,
)
from rag_backend.api.routes.carousels.editorial_workflow_routes_review import (
    with_final_review,
)
from rag_backend.api.routes.carousels.editorial_workflow_routes_support import (
    build_editorial_workflow_service,
    build_editorial_workflow_state_response,
    bump_resume_lock_version,
    ensure_no_artifact_mutation_in_progress,
    ensure_resume_not_in_progress,
    ensure_resume_reviewer_access,
    ensure_structured_feedback_allowed,
    load_persona,
    sanitize_structured_feedback,
    validate_resume_action,
    validate_resume_workflow_gates,
)
from rag_backend.api.routes.carousels.editorial_workflow_routes_validate import (
    _ResumeGateContext,
)
from rag_backend.api.routes.carousels.editorial_workflow_run_metadata import (
    RunMetadataInput,
    apply_run_metadata,
)
from rag_backend.api.routes.carousels.revise_with_edits import edits_taken_along
from rag_backend.api.schemas.carousel_conflict import CarouselConflictResponse
from rag_backend.api.schemas.carousel_workflow import (
    EditorialWorkflowResumeAcceptedResponse,
    EditorialWorkflowResumeRequest,
    EditorialWorkflowStartRequest,
    EditorialWorkflowStateResponse,
)
from rag_backend.application.services.carousel.carousel_run_stage import get_run_stage
from rag_backend.application.services.carousel.carousel_run_work import get_run_work
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    SSE_EVENT_KEEPALIVE,
    SSE_PAYLOAD_FIELD_EVENT,
    format_sse_event,
)
from rag_backend.application.services.carousel.provider_errors import (
    classify_provider_error,
    provider_retry_after,
)
from rag_backend.application.services.carousel.workflow_sse_hub import (
    WorkflowSseSubscriberLimitError,
    get_workflow_sse_hub,
)
from rag_backend.domain.citations import ERR_SOURCES_REQUIRED
from rag_backend.domain.constants.access_control import ERR_INVALID_REQUEST
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.constants.carousel_workflow import (
    ERR_PROVIDER_RATE_LIMITED,
    ERR_RESEARCH_SYNTHESIS_FAILED,
    ERR_WORKFLOW_SSE_SUBSCRIBER_LIMIT,
    PHASE_STATUS_IN_PROGRESS,
    REVIEW_ACTION_APPROVE,
)
from rag_backend.domain.constants.rate_limits import (
    RATE_LIMIT_AI_ENDPOINTS,
    RATE_LIMIT_SSE_STREAM,
)
from rag_backend.domain.constants.workflow_validation import ERR_SELF_REVIEW
from rag_backend.modules.business_profile import (
    carousel_company_key,
    carousel_profile,
    is_tenant_carousel,
)
from rag_backend.modules.editorial import (
    EditorialWorkflowHandlers,
    StartWorkflowCommand,
)
from rag_backend.modules.generation_queue import (
    WorkflowResumePayload,
    hold_project_drive,
    run_turn,
    stage_workflow_resume,
)
from rag_backend.modules.studio_companies import take_request

logger = structlog.get_logger(__name__)

router = APIRouter(
    tags=["carousel_editorial_workflow"], dependencies=[RequireEditorialWorkflow]
)

EditorialWorkflowHandlersDep = Annotated[
    EditorialWorkflowHandlers, Depends(get_editorial_workflow_handlers)
]


@router.get(
    "/carousels/{project_id}/workflow/state",
    response_model=EditorialWorkflowStateResponse,
    summary="Get editorial carousel workflow state",
)
async def get_editorial_workflow_state(
    project_id: UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: EditorUser,
    handlers: EditorialWorkflowHandlersDep,
) -> EditorialWorkflowStateResponse:
    """Return persisted workflow state for UI polling.

    Run metadata (for banner reconstruction on reload) is attached only while the merged
    state reports in_progress.
    """
    project = await get_carousel_project_for_workflow_user(db, project_id, current_user)
    engine = build_editorial_workflow_service(request)
    view = await handlers.get_state(engine, str(project_id))
    if view is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERR_INVALID_REQUEST,
        )
    response = build_editorial_workflow_state_response(
        dict(view.state),
        phase_progress=view.phase_progress,
        lock_version=view.lock_version,
    )
    entity = project.to_entity()
    response = await with_final_review(
        db, apply_checklist_slides(response, entity), (entity, view.state)
    )
    turn = await run_turn(db, str(project_id))
    return apply_run_metadata(
        response,
        RunMetadataInput(
            run_started_at=turn.started_at or project.run_started_at,
            run_stage=get_run_stage(str(project_id)),
            run_work=get_run_work(str(project_id)),
            action=turn.action,
            waiting_ahead=turn.ahead,
            running=project.phase_status == PHASE_STATUS_IN_PROGRESS,
            at_gate=view.state.get("decision_taken", False),
        ),
    )


@router.post(
    "/carousels/{project_id}/workflow/start",
    response_model=EditorialWorkflowStateResponse,
    summary="Start editorial carousel workflow",
)
@limiter.limit(RATE_LIMIT_AI_ENDPOINTS)
async def start_editorial_workflow(
    request: Request,
    project_id: UUID,
    body: EditorialWorkflowStartRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: EditorUser,
    handlers: EditorialWorkflowHandlersDep,
) -> EditorialWorkflowStateResponse:
    """Run AI synthesis, outline, and draft phases then pause at human gates.

    Only the project's persona id is kept, never the row: a held row stays in the
    session identity map with its server-side updated_at expired after the engine's
    flush, and the ACL re-read would lazy-load it outside the greenlet. The wizard's
    persona applies when the request names none, so the persona gate covers both modes.

    The start drives the project in this request, so it holds the project's drive
    lock (the generation worker's ownership primitive) and answers 409
    ``mutation_in_progress`` while the worker drives it. Engine errors are logged; a synthesis parse error gets its specific detail and any
    other ValueError keeps the generic one. A provider outage or rate limit during the
    synchronous start surfaces as a structured retryable error, not a generic 500; other
    errors re-raise unchanged.
    """
    project = await get_carousel_project_for_user(db, project_id, current_user)
    project_persona_id, company_key = project.persona_id, carousel_company_key(project)
    reviewing_company = company_key if is_tenant_carousel(project) else None
    del project
    if body.reviewer_id is not None:
        await validate_reviewer_user(db, body.reviewer_id, reviewing_company)
        if body.reviewer_id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERR_SELF_REVIEW,
            )
    engine = build_editorial_workflow_service(request)
    persona = await load_persona(db, body.persona_id or project_persona_id, company_key)
    sanitized_sources = [
        {
            **source.model_dump(),
            "title": sanitize_llm_input(source.title),
            "content": sanitize_llm_input(source.content),
        }
        for source in body.sources
    ]
    try:
        async with hold_project_drive(db, str(project_id)):
            view = await handlers.start(
                engine,
                StartWorkflowCommand(
                    project_id=str(project_id),
                    workflow_input=EditorialWorkflowStartInput(
                        topic=sanitize_llm_input(body.topic),
                        audience=sanitize_llm_input(body.audience),
                        brief=sanitize_llm_input(body.brief),
                        sources=sanitized_sources,
                        persona=persona,
                        user_id=current_user.id,
                        reviewer_id=body.reviewer_id,
                    ),
                ),
            )
    except ValueError as exc:
        logger.exception(
            "workflow_start_failed",
            project_id=str(project_id),
            error=str(exc),
        )
        detail = (
            ERR_RESEARCH_SYNTHESIS_FAILED
            if str(exc) == ERR_INVALID_JSON
            else ERR_INVALID_REQUEST
        )
        if str(exc) == ERR_SOURCES_REQUIRED:
            detail = ERR_SOURCES_REQUIRED
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        ) from None
    except Exception as exc:
        provider_detail = classify_provider_error(exc)
        if provider_detail is None:
            raise
        logger.exception(
            "workflow_start_provider_error",
            project_id=str(project_id),
            detail=provider_detail,
            error=str(exc),
        )
        status_code = (
            status.HTTP_429_TOO_MANY_REQUESTS
            if provider_detail == ERR_PROVIDER_RATE_LIMITED
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        retry_after = provider_retry_after(exc)
        raise HTTPException(
            status_code=status_code,
            detail=provider_detail,
            headers={"Retry-After": retry_after} if retry_after else None,
        ) from None
    return await with_checklist_slides(
        db,
        project_id,
        build_editorial_workflow_state_response(
            dict(view.state),
            phase_progress=view.phase_progress,
            lock_version=view.lock_version,
        ),
    )


@router.post(
    "/carousels/{project_id}/workflow/resume",
    response_model=EditorialWorkflowResumeAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Resume editorial carousel workflow",
    responses={
        status.HTTP_202_ACCEPTED: {
            "model": EditorialWorkflowResumeAcceptedResponse,
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Typed conflict: run in progress, version conflict, revision "
                "cap exceeded, or artifact mutation in progress (AE-0316)"
            ),
            "model": CarouselConflictResponse,
        },
    },
)
@limiter.limit(RATE_LIMIT_AI_ENDPOINTS)
async def resume_editorial_workflow(
    request: Request,
    project_id: UUID,
    body: EditorialWorkflowResumeRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: EditorUser,
    handlers: EditorialWorkflowHandlersDep,
) -> JSONResponse:
    """Accept human review and resume workflow asynchronously (RW-010)."""
    call = ResumeCall(request, db, current_user, handlers)
    payload = await accept_resume(call, project_id, body)
    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content=payload.model_dump(),
    )


@dataclass(frozen=True)
class ResumeCall:
    """Who asks for the resume, and with which request-scoped collaborators.

    ``clean_feedback`` is the request's structured feedback when its texts were cleaned
    already; it is queued as it is.
    """

    request: Request
    db: AsyncSession
    user: UserModel
    handlers: EditorialWorkflowHandlers
    clean_feedback: dict[str, object] | None = None


async def accept_resume(
    call: ResumeCall, project_id: UUID, body: EditorialWorkflowResumeRequest
) -> EditorialWorkflowResumeAcceptedResponse:
    """Check a review and queue it for the generation worker.

    Structured feedback is validated before the lock is bumped: a 422 after the bump
    would leave the client on a stale version and reset its edits. The resume is
    queued for the generation worker in the same transaction as the lock bump and
    the ``in_progress`` flip: the web process never runs the phase.
    """
    db = call.db
    project = await get_carousel_project_for_workflow_user(db, project_id, call.user)
    carousel_profile(project)
    safe_feedback = validate_resume_action(body)
    ensure_resume_reviewer_access(project, call.user)
    engine = build_editorial_workflow_service(call.request)
    workflow_state = await engine.get_workflow_state(str(project_id))
    ensure_resume_not_in_progress(project, workflow_state)
    await ensure_no_artifact_mutation_in_progress(db, str(project_id))
    await validate_resume_workflow_gates(
        body,
        workflow_state,
        ctx=_ResumeGateContext(
            db=db, project_id=str(project_id), project_title=project.topic
        ),
    )
    await ensure_structured_feedback_allowed(engine, str(project_id), body)
    structured = call.clean_feedback or sanitize_structured_feedback(
        body.structured_feedback
    )
    edits = await edits_taken_along(db, engine, (str(project_id), body))
    if body.action != REVIEW_ACTION_APPROVE:
        await take_request(db)
    new_lock_version = await bump_resume_lock_version(
        db,
        str(project_id),
        body.expected_version,
    )
    await stage_workflow_resume(
        db,
        WorkflowResumePayload(
            project_id=str(project_id),
            action=body.action,
            reviewer_id=str(call.user.id),
            feedback=safe_feedback or None,
            project_title=project.topic,
            structured_feedback={**(structured or {}), **edits} or None,
        ),
        new_lock_version,
    )
    current_phase = await call.handlers.mark_resume_in_progress(engine, str(project_id))
    return EditorialWorkflowResumeAcceptedResponse(
        accepted=True,
        project_id=str(project_id),
        current_phase=current_phase,
        phase_status=PHASE_STATUS_IN_PROGRESS,
        lock_version=new_lock_version,
    )


@router.get(
    "/carousels/{project_id}/workflow/stream",
    summary="Stream editorial workflow phase updates",
)
@limiter.limit(RATE_LIMIT_SSE_STREAM)
async def stream_editorial_workflow(
    project_id: UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: EditorUser,
    handlers: EditorialWorkflowHandlersDep,
) -> StreamingResponse:
    """SSE stream of the current workflow phase for UI-016."""
    project = await get_carousel_project_for_workflow_user(
        db,
        project_id,
        current_user,
    )
    hub = get_workflow_sse_hub()
    if not hub.can_accept_subscriber(str(project_id)):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=ERR_WORKFLOW_SSE_SUBSCRIBER_LIMIT,
        )
    phase_progress = (
        project.phase_progress if isinstance(project.phase_progress, dict) else None
    )
    engine = build_editorial_workflow_service(request)

    async def event_generator() -> AsyncIterator[str]:
        event_id = 0
        try:
            async for payload in handlers.stream_phase_updates(
                engine,
                str(project_id),
                phase_progress=phase_progress,
            ):
                if payload.get(SSE_PAYLOAD_FIELD_EVENT) == SSE_EVENT_KEEPALIVE:
                    yield ": keepalive\n\n"
                    continue
                event_id += 1
                yield format_sse_event(payload, event_id=event_id)
        except WorkflowSseSubscriberLimitError as exc:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=ERR_WORKFLOW_SSE_SUBSCRIBER_LIMIT,
            ) from exc

    return StreamingResponse(event_generator(), media_type=MEDIA_TYPE_STREAM)


__all__ = ["ResumeCall", "accept_resume", "router"]
