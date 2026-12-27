/**
 * `editorial` — bounded-context public contract.
 *
 * Owns the carousel-authoring workspace + the editorial review workflow
 * (notifications, content calendar, kanban, collaborative editing) migrated
 * from the legacy `features/create` and `features/workflow` folders. This
 * barrel is the ONLY import surface for cross-context and `app/` consumers;
 * everything else under `modules/editorial/**` is internal.
 *
 * Subdivisions:
 *   - `workspace/` — carousel creation hooks, the editorial workflow driver,
 *     and the slide/presentation review utilities (was `features/create`).
 *   - `workflow/`  — review workflow surface: notifications, content calendar,
 *     kanban, collaborative edit/lock (was `features/workflow`).
 *
 * See `src/modules/README.md` for the public-contract convention.
 */

export type {
  CreateWorkflowControlsProps,
  WorkflowFeedback,
} from "./workspace/types";

export type {
  BlogAiSuggestResult,
  BlogAiImproveResult,
  VoiceScoreResult,
  RubricEvaluationResult,
  ContentSource,
  SlideValidationViolation,
  ViolationSeverity,
  SlideValidationReport,
  LocalizedSlideReview,
  SlideImagePrompt,
  WorkflowPhaseStatus,
  EditorialWorkflowState,
  RoundAnswer,
} from "./workspace/types-ai";

export {
  useCreateCarousel,
  useCarouselProject,
  useDeleteCarousel,
  useAvailableStrategies,
  useRegenerateSlides,
} from "./workspace/hooks";
export {
  useEditorialWorkflow,
  type EditorialReviseOptions,
} from "./workspace/hooks/use-editorial-workflow";
export { useGenerationLog } from "./workspace/hooks/use-generation-log";
export {
  creatorPhotoKeys,
  photoInUse,
  useCreatorPhotos,
  useDeleteCreatorPhoto,
  useUploadCreatorPhoto,
  type CreatorPhoto,
  type PhotoInUse,
} from "./workspace/hooks/use-creator-photos";
export {
  useSaveCarouselHook,
  type SaveHookResponse,
} from "./workspace/hooks/use-save-hook";
export type {
  GenerationLogView,
  SaveHookInput,
  UploadCreatorPhotoInput,
} from "./workspace/hooks/types";
export {
  useRepairCarousel,
  type RepairCarouselResponse,
  type RepairSlideDiff,
} from "./workspace/hooks/use-repair-carousel";

export { AutoRepairButton } from "./workspace/components/auto-repair-button";
export { CoverPromptField } from "./workspace/components/cover-prompt-field";
export { CoverPromptSuggestions } from "./workspace/components/cover-prompt-suggestions";
export { HookPicker } from "./workspace/components/hook-picker";
export { ImagePromptReview } from "./workspace/components/image-prompt-review";
export { WorkflowFailedCard } from "./workspace/components/workflow-failed-card";
export type {
  AutoRepairButtonProps,
  HookPickerProps,
  ImagePromptReviewProps,
  WorkflowFailedCardProps,
} from "./workspace/components/types";

export {
  useFieldErrorMessage,
  useViolationFieldLabel,
} from "./workspace/hooks/use-field-error-message";

export {
  asRecord,
  hasBlockingPresentationViolations,
  listPresentationViolations,
  listContentGateViolations,
  listContentReviewViolations,
  isWarningViolation,
  VIOLATION_SEVERITY_WARNING,
} from "./workspace/lib/presentation-review-utils";

export { resolveLocalizedSlides } from "./workspace/lib/presentation-slide-resolution";

export type { ReviewAssignmentPayload, ContentLock } from "./workflow/types";

export { useContentCalendar } from "./workflow/hooks/use-content-calendar";
export { useWorkflowKanban } from "./workflow/hooks/use-workflow-kanban";
export { useWorkflowPostAction } from "./workflow/hooks/use-workflow-post-action";
export { useGenerationQueue } from "./workflow/hooks/use-generation-queue";
export { useCarouselReprocess } from "./workflow/hooks/use-carousel-reprocess";
export { useCarouselRetry } from "./workflow/hooks/use-carousel-retry";
export type {
  CarouselReprocessState,
  GenerationQueueReprocessTarget,
  GenerationQueueState,
  WorkflowPostActionResult,
} from "./workflow/hooks/types";
export type {
  CalendarItem,
  ContentCalendar,
  KanbanCard,
  KanbanColumn,
  WorkflowKanban,
} from "./workflow/hooks/types";
export { useNotifications } from "./workflow/hooks/use-notifications";
export { useCollaborativeEdit } from "./workflow/hooks/use-collaborative-edit";

export { NotificationCenter } from "./workflow/components/notification-center";
export { CarouselReprocess } from "./workflow/components/carousel-reprocess";
export { CarouselRetryAction } from "./workflow/components/carousel-retry-action";
export { ReviewAssignmentPanel } from "./workflow/components/review-assignment-panel";
export { ScheduledPublishPicker } from "./workflow/components/scheduled-publish-picker";
export { VersionDiffView } from "./workflow/components/version-diff-view";
export { BlogPostEditExtras } from "./workflow/components/blog-post-edit-extras";

export { isLockedByAnotherUser } from "./workflow/utils/collaborative-lock";
