"""Public facade for the editorial bounded context.

**This file is the module's public API.** Cross-module code SHALL import only
the symbols re-exported here (also re-exported from the package ``__init__``);
everything else under ``rag_backend.modules.editorial.*`` is private to the
module (Import Linter contract ``editorial-public-facade``).

The facade exposes:

* ``EditorialService`` — the use-case entry point (scaffolding);
* ``EditorialProject`` / ``EditorialWorkflow`` — the editorial aggregate and its
  workflow value object (new, fully typed);
* ``CarouselProject`` / ``CarouselSlide`` / ``CarouselStatus`` /
  ``CarouselTheme`` / ``ResearchSource`` / ``ResearchSourceType`` — the carousel
  entities (re-exported, identical objects) so existing callers keep resolving;
* ``CarouselRepository`` — the carousel persistence port (re-exported,
  object-identity shim);
* the workflow status language (phases, phase statuses, review actions,
  interrupt types, caps) — re-exported from the canonical
  ``rag_backend.domain.constants.carousel_workflow`` (no new strings);
* ``EditorialAdapters`` / ``EditorialModule`` / ``bootstrap_module`` — the
  composition root (manual constructor injection);
* ``CarouselAutomationAcl`` and the ``build_start_input`` /
  ``build_resume_input`` / ``content_approve_blocker`` / ``is_provider_outage``
  helpers — the autopilot's automation seam (no legacy carousel imports);
* ``settle_abandoned_carousel`` / ``AbandonedCarouselSettle`` — rejects the
  carousel of an abandoned autopilot escalation that still waits unchanged.

Consumers SHALL NOT import internals such as
``rag_backend.modules.editorial.application.service`` or
``rag_backend.modules.editorial.domain.models`` directly.
"""

from rag_backend.domain.constants.carousel_autofix import (
    AUTOFIX_STATUS_CONFLICT,
    AUTOFIX_STATUS_FIXED,
    AUTOFIX_STATUS_NOTHING_TO_FIX,
)
from rag_backend.modules.editorial.application.service import (
    EditorialPorts,
    EditorialService,
)
from rag_backend.modules.editorial.application.workflow_handlers import (
    EditorialWorkflowHandlers,
    StartWorkflowCommand,
    WorkflowEngine,
    WorkflowStateView,
)
from rag_backend.modules.editorial.bootstrap import (
    EditorialAdapters,
    EditorialModule,
    bootstrap_module,
)
from rag_backend.modules.editorial.domain.models import (
    CarouselProject,
    CarouselSlide,
    CarouselStatus,
    CarouselTheme,
    EditorialProject,
    EditorialWorkflow,
    ResearchSource,
    ResearchSourceType,
)
from rag_backend.modules.editorial.domain.ports import (
    ApprovalPort,
    CarouselRepository,
    OptimisticLockingPort,
    PublicReleasePort,
    ReviewDecisionPort,
    ReviewerAssignmentPort,
    SourceMaterialPort,
)
from rag_backend.modules.editorial.domain.queue_metadata import ProjectQueueMetadata
from rag_backend.modules.editorial.domain.release import (
    ApprovalState,
    PublicReleaseState,
)
from rag_backend.modules.editorial.domain.status import (
    CAROUSEL_EDITORIAL_WORKFLOW_STATUS_DRAFT,
    CAROUSEL_WORKFLOW_PHASES,
    DEFAULT_PHASE_RETRY_CAP,
    DEFAULT_REVISION_CAP_PER_PHASE,
    FINAL_REVIEW_SEND_BACK_PHASES,
    INTERRUPT_TYPE_CONTENT_REVIEW,
    INTERRUPT_TYPE_DESIGN_REVIEW,
    INTERRUPT_TYPE_FINAL_REVIEW,
    INTERRUPT_TYPE_IMAGE_REVIEW,
    INTERRUPT_TYPE_OUTLINE_REVIEW,
    INTERRUPT_TYPE_RESEARCH_REVIEW,
    PHASE_BRIEF,
    PHASE_CONTENT,
    PHASE_DESIGN,
    PHASE_FINAL_REVIEW,
    PHASE_IMAGES,
    PHASE_OUTLINE,
    PHASE_PUBLISHED,
    PHASE_RESEARCH,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_FAILED,
    PHASE_STATUS_IN_PROGRESS,
    PHASE_STATUS_PENDING,
    PHASE_STATUS_REJECTED,
    RESUME_ROUTE_SUPPORTED_ACTIONS,
    REVIEW_ACTION_APPROVE,
    REVIEW_ACTION_EDIT,
    REVIEW_ACTION_REJECT,
    REVIEW_ACTION_REVISE,
    REVIEW_ACTIONS,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)
from rag_backend.modules.editorial.infrastructure.abandoned_carousel import (
    AbandonedCarouselSettle,
    settle_abandoned_carousel,
)
from rag_backend.modules.editorial.infrastructure.approval_facts import (
    ApprovalFacts,
    approval_facts,
)
from rag_backend.modules.editorial.infrastructure.carousel_automation import (
    AutomationResume,
    AutomationResumeInput,
    AutomationStart,
    CarouselAutomationAcl,
    CarouselReviewRow,
    EditorialWorkflowEngine,
    RunHeartbeat,
    build_resume_input,
    build_start_input,
    content_approve_blocker,
    is_provider_outage,
    slides_in_config,
    slides_in_own_words,
)
from rag_backend.modules.editorial.infrastructure.carousel_automation_run import (
    AutomationClaim,
    AutomationRun,
    claim_automation_phase,
    redrive_automation_phase,
    run_automation_phase,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover import (
    CoverImageRequest,
    CoverSwitchRequest,
    StoredCoverImage,
    cover_image_file,
    delete_cover_images,
    slide_cover_switch_service,
    store_cover_image,
    switch_slide_cover,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_autoselect import (
    selecting_cover_task,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_autostart import (
    AutoCoverOutcome,
    MonthlyCoverLimit,
    schedule_autopilot_cover,
    select_cover_at_gate,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
    CoverRunWiring,
    cover_generation_input,
    cover_generation_runner,
    cover_generation_service,
    cover_generation_task,
    cover_run_wiring,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_pick import (
    cover_pick_service,
)
from rag_backend.modules.editorial.infrastructure.carousel_cover_review_switch import (
    CoverReviewTarget,
    reviewing_cover_task,
)
from rag_backend.modules.editorial.infrastructure.carousel_owner_autofix import (
    GateRepairReport,
    OwnerAutofixReport,
    OwnerAutofixRequest,
    OwnerIssues,
    inspect_owner_issues,
    run_gate_repair,
    run_owner_autofix,
)
from rag_backend.modules.editorial.infrastructure.carousel_project_lock import (
    carousel_project_lock,
    carousel_project_lock_key,
    is_carousel_project_lock_held,
    is_carousel_project_lock_held_session,
)
from rag_backend.modules.editorial.infrastructure.carousel_project_write_owner import (
    CarouselProjectWriteOwner,
    RetryRow,
)
from rag_backend.modules.editorial.infrastructure.carousel_queue_metadata import (
    project_queue_metadata,
)
from rag_backend.modules.editorial.infrastructure.carousel_quiet_start import (
    QuietRunStart,
)
from rag_backend.modules.editorial.infrastructure.carousel_rubric_acl import (
    CarouselRubricAcl,
    RubricChoiceError,
    RubricUser,
)
from rag_backend.modules.editorial.infrastructure.carousel_run_progress import (
    read_project_owner_id,
    read_run_fence,
    write_run_heartbeat,
    write_run_heartbeat_once,
    write_run_heartbeat_with_retry,
)
from rag_backend.modules.editorial.infrastructure.carousel_slide_fix import (
    SlideFixAttemptReport,
    SlideFixModelFactory,
    SlideFixReport,
    SlideFixRequest,
    SlideFixSlideReport,
    run_slide_fix,
)
from rag_backend.modules.editorial.infrastructure.company_slide_fix import (
    company_fix_needed,
    run_company_slide_fix,
)
from rag_backend.modules.editorial.infrastructure.cover_review_state import (
    EditorialReviewState,
    current_lock_version,
    lock_carousel_row,
    review_reopened,
)
from rag_backend.modules.editorial.infrastructure.deployed_profile_guard import (
    ensure_deployed_profile,
)
from rag_backend.modules.editorial.infrastructure.editorial_port_adapters import (
    AclApprovalAdapter,
    AclOptimisticLockingAdapter,
    AclPublicReleaseAdapter,
    AclReviewerAssignmentAdapter,
    EngineReviewDecisionAdapter,
    EngineSourceMaterialAdapter,
    ReviewWorkflowEngine,
    SourceSynthesisEngine,
)
from rag_backend.modules.editorial.infrastructure.final_approval_check import (
    ensure_final_approvable,
)
from rag_backend.modules.editorial.infrastructure.found_cover import (
    FoundCoverImage,
    own_photo_cover,
    shown_cover,
    store_found_cover,
)
from rag_backend.modules.editorial.infrastructure.legacy_carousel_acl import (
    EditorialProjectView,
    LegacyCarouselAcl,
)
from rag_backend.modules.editorial.infrastructure.pov_inputs import (
    PovInputsAcl,
    as_uuid,
)
from rag_backend.modules.editorial.infrastructure.review_reopen import (
    ApprovalReopen,
    CheckpointEngineReopener,
    CheckpointReopener,
)
from rag_backend.modules.editorial.infrastructure.run_trace_scope import (
    open_run_trace_scope,
)
from rag_backend.modules.editorial.infrastructure.saved_cover_fallback import (
    use_least_used_cover,
)
from rag_backend.modules.editorial.infrastructure.saved_covers import (
    SavedCoverChoice,
    SavedCovers,
    bind_saved_cover,
    carousel_shelf,
    request_shelf,
)

__all__ = [
    "AUTOFIX_STATUS_CONFLICT",
    "AUTOFIX_STATUS_FIXED",
    "AUTOFIX_STATUS_NOTHING_TO_FIX",
    "CAROUSEL_EDITORIAL_WORKFLOW_STATUS_DRAFT",
    "CAROUSEL_WORKFLOW_PHASES",
    "DEFAULT_PHASE_RETRY_CAP",
    "DEFAULT_REVISION_CAP_PER_PHASE",
    "FINAL_REVIEW_SEND_BACK_PHASES",
    "INTERRUPT_TYPE_CONTENT_REVIEW",
    "INTERRUPT_TYPE_DESIGN_REVIEW",
    "INTERRUPT_TYPE_FINAL_REVIEW",
    "INTERRUPT_TYPE_IMAGE_REVIEW",
    "INTERRUPT_TYPE_OUTLINE_REVIEW",
    "INTERRUPT_TYPE_RESEARCH_REVIEW",
    "PHASE_BRIEF",
    "PHASE_CONTENT",
    "PHASE_DESIGN",
    "PHASE_FINAL_REVIEW",
    "PHASE_IMAGES",
    "PHASE_OUTLINE",
    "PHASE_PUBLISHED",
    "PHASE_RESEARCH",
    "PHASE_STATUS_APPROVED",
    "PHASE_STATUS_AWAITING_HUMAN",
    "PHASE_STATUS_FAILED",
    "PHASE_STATUS_IN_PROGRESS",
    "PHASE_STATUS_PENDING",
    "PHASE_STATUS_REJECTED",
    "RESUME_ROUTE_SUPPORTED_ACTIONS",
    "REVIEW_ACTIONS",
    "REVIEW_ACTION_APPROVE",
    "REVIEW_ACTION_EDIT",
    "REVIEW_ACTION_REJECT",
    "REVIEW_ACTION_REVISE",
    "WORKFLOW_STATUS_APPROVED_FOR_PUBLISH",
    "AbandonedCarouselSettle",
    "AclApprovalAdapter",
    "AclOptimisticLockingAdapter",
    "AclPublicReleaseAdapter",
    "AclReviewerAssignmentAdapter",
    "ApprovalFacts",
    "ApprovalPort",
    "ApprovalReopen",
    "ApprovalState",
    "AutoCoverOutcome",
    "AutomationClaim",
    "AutomationResume",
    "AutomationResumeInput",
    "AutomationRun",
    "AutomationStart",
    "CarouselAutomationAcl",
    "CarouselProject",
    "CarouselProjectWriteOwner",
    "CarouselRepository",
    "CarouselReviewRow",
    "CarouselRubricAcl",
    "CarouselSlide",
    "CarouselStatus",
    "CarouselTheme",
    "CheckpointEngineReopener",
    "CheckpointReopener",
    "CoverImageRequest",
    "CoverReviewTarget",
    "CoverRunWiring",
    "CoverSwitchRequest",
    "EditorialAdapters",
    "EditorialModule",
    "EditorialPorts",
    "EditorialProject",
    "EditorialProjectView",
    "EditorialReviewState",
    "EditorialService",
    "EditorialWorkflow",
    "EditorialWorkflowEngine",
    "EditorialWorkflowHandlers",
    "EngineReviewDecisionAdapter",
    "EngineSourceMaterialAdapter",
    "FoundCoverImage",
    "GateRepairReport",
    "LegacyCarouselAcl",
    "MonthlyCoverLimit",
    "OptimisticLockingPort",
    "OwnerAutofixReport",
    "OwnerAutofixRequest",
    "OwnerIssues",
    "PovInputsAcl",
    "ProjectQueueMetadata",
    "PublicReleasePort",
    "PublicReleaseState",
    "QuietRunStart",
    "ResearchSource",
    "ResearchSourceType",
    "RetryRow",
    "ReviewDecisionPort",
    "ReviewWorkflowEngine",
    "ReviewerAssignmentPort",
    "RubricChoiceError",
    "RubricUser",
    "RunHeartbeat",
    "SavedCoverChoice",
    "SavedCovers",
    "SlideFixAttemptReport",
    "SlideFixModelFactory",
    "SlideFixReport",
    "SlideFixRequest",
    "SlideFixSlideReport",
    "SourceMaterialPort",
    "SourceSynthesisEngine",
    "StartWorkflowCommand",
    "StoredCoverImage",
    "WorkflowEngine",
    "WorkflowStateView",
    "approval_facts",
    "as_uuid",
    "bind_saved_cover",
    "bootstrap_module",
    "build_resume_input",
    "build_start_input",
    "carousel_project_lock",
    "carousel_project_lock_key",
    "carousel_shelf",
    "claim_automation_phase",
    "company_fix_needed",
    "content_approve_blocker",
    "cover_generation_input",
    "cover_generation_runner",
    "cover_generation_service",
    "cover_generation_task",
    "cover_image_file",
    "cover_pick_service",
    "cover_run_wiring",
    "current_lock_version",
    "delete_cover_images",
    "ensure_deployed_profile",
    "ensure_final_approvable",
    "inspect_owner_issues",
    "is_carousel_project_lock_held",
    "is_carousel_project_lock_held_session",
    "is_provider_outage",
    "lock_carousel_row",
    "open_run_trace_scope",
    "own_photo_cover",
    "project_queue_metadata",
    "read_project_owner_id",
    "read_run_fence",
    "redrive_automation_phase",
    "request_shelf",
    "review_reopened",
    "reviewing_cover_task",
    "run_automation_phase",
    "run_company_slide_fix",
    "run_gate_repair",
    "run_owner_autofix",
    "run_slide_fix",
    "schedule_autopilot_cover",
    "select_cover_at_gate",
    "selecting_cover_task",
    "settle_abandoned_carousel",
    "shown_cover",
    "slide_cover_switch_service",
    "slides_in_config",
    "slides_in_own_words",
    "store_cover_image",
    "store_found_cover",
    "switch_slide_cover",
    "use_least_used_cover",
    "write_run_heartbeat",
    "write_run_heartbeat_once",
    "write_run_heartbeat_with_retry",
]
