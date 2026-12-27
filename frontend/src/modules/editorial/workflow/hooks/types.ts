import type { RefObject } from "react";
import type { QueryClient } from "@tanstack/react-query";
import type { QueueAction } from "@/constants/workflow";
import type { QueueBoard } from "@/schemas/generation-queue";
import type {
  CarouselReprocessCapability,
  ManualReprocessResponse,
} from "@/schemas/carousel-reprocess";
import type { CarouselRetryCapability } from "@/schemas/carousel-retry";
import type { NeonToastVariant } from "@/components/molecules/neon-toast";
/**
 * Editorial workflow hook data-shape types (colocated `types.ts`).
 *
 * Per the component-type-location convention (
 * `frontend/scripts/component-type-location.config.mjs`), object-shape types
 * live here rather than inline in the hook `.ts` files.
 */

export interface CalendarItem {
  id: string;
  content_type: string;
  title: string;
  status: string;
  event_date: string;
  is_scheduled?: boolean;
  phase?: string;
  phase_status?: string;
}

export interface ContentCalendar {
  items: CalendarItem[];
  start: string;
  end: string;
  total: number;
}

export interface KanbanCard {
  id: string;
  title: string;
  topic: string;
  current_phase: string;
  phase_status: string;
  workflow_status?: string | null;
  updated_at: string | null;
  /** The caller may archive or restore it (owner or admin, not a reviewer). */
  can_archive?: boolean;
  /** Why the archive rules refuse it now, if they do. */
  archive_refusal?: string | null;
  /** The step a run is making right now, if one is. */
  step_now?: string | null;
}

export interface KanbanColumn {
  phase: string;
  cards: KanbanCard[];
}

export interface WorkflowKanban {
  columns: KanbanColumn[];
}

export interface WorkflowPostActionMessages {
  success: string;
  failed: string;
}

export interface WorkflowPostActionResult {
  submitting: boolean;
  message: string | null;
  post: (url: string, body: object) => Promise<void>;
}

export interface GenerationQueueMaintenanceState {
  processPending: boolean;
  processError: string | null;
  processQueue: () => Promise<void>;
}

export type GenerationQueueReprocessTarget =
  | { expectedVersion?: number; projectId?: never }
  | { expectedVersion: number; projectId: string };

export interface GenerationQueueLoadResult {
  board: QueueBoard | null;
  error: string | null;
  forbidden: boolean;
}

type GenerationQueuePostOutcome =
  | "done"
  | "notAllowed"
  | "forbidden"
  | "failed";

export interface GenerationQueueActionResult {
  outcome: GenerationQueuePostOutcome;
  refusalCode: string | null;
}

export interface GenerationQueueActionState {
  pending: ReadonlySet<string>;
  actionError: string | null;
  act: (
    action: QueueAction,
    id: string,
    reprocess?: GenerationQueueReprocessTarget,
  ) => Promise<void>;
}

/** The queue panel's data, the buttons in flight and the last button's error. */
export interface GenerationQueueState
  extends GenerationQueueMaintenanceState, GenerationQueueActionState {
  board: QueueBoard | null;
  error: string | null;
  /** Latched once the queue API answers 403 (admin-only surface). */
  forbidden: boolean;
}

export interface GenerationQueueMaintenanceDeps {
  load: () => Promise<void>;
  translate: (key: string) => string;
  processInFlightRef: RefObject<boolean>;
  setProcessPending: (pending: boolean) => void;
  setProcessError: (message: string | null) => void;
}

export interface UseCarouselReprocessOptions {
  projectId: string;
  enabled: boolean;
  fallbackExpectedVersion?: number;
  /** Whether the carousel's last run broke. */
  failed?: boolean;
  refreshWorkflow: () => Promise<unknown>;
}

export interface CarouselReprocessRequest {
  expectedVersion: number;
  runId: string | null;
}

export interface CarouselReprocessErrorDeps {
  projectId: string;
  queryClient: QueryClient;
  refreshWorkflow: () => Promise<unknown>;
  translate: (key: string) => string;
  setActionError: (message: string | null) => void;
}

export interface CarouselReprocessRunDeps extends CarouselReprocessErrorDeps {
  enabled: boolean;
  capability: CarouselReprocessCapability | null;
  fallbackExpectedVersion?: number;
  inFlightRef: RefObject<boolean>;
  setPending: (pending: boolean) => void;
  markProgressRequested: (runId: string) => void;
  mutateAsync: (
    input: CarouselReprocessRequest,
  ) => Promise<ManualReprocessResponse>;
}

export interface CarouselReprocessActionState {
  pending: boolean;
  canSubmit: boolean;
  actionError: string | null;
  reprocess: () => Promise<void>;
}

/** Where the carousel's run stands, as the queue tells it. */
export interface CarouselReprocessStanding {
  capability: CarouselReprocessCapability | null;
  forbidden: boolean;
  loadError: string | null;
  progressVisible: boolean;
  /** The run a person asked for here broke too. */
  failedAgain: boolean;
  /** The run just broke, and the API does not say yet what can be done. */
  checking: boolean;
}

export interface CarouselReprocessState extends Omit<
  CarouselReprocessStanding,
  "loadError"
> {
  pending: boolean;
  canSubmit: boolean;
  error: string | null;
  reprocess: () => Promise<void>;
}

/** The workflow fields the Retry reads; any change re-reads the capability. */
export interface CarouselRetryWorkflowState {
  current_phase: string;
  phase_status: string;
  lock_version?: number;
}

export interface UseCarouselRetryOptions {
  projectId: string;
  enabled: boolean;
  workflowState: CarouselRetryWorkflowState | null;
  refreshWorkflow: () => Promise<unknown>;
}

export interface CarouselRetryToast {
  id: number;
  message: string;
  variant: NeonToastVariant;
}

export interface CarouselRetryState {
  capability: CarouselRetryCapability | null;
  pending: boolean;
  canSubmit: boolean;
  error: string | null;
  /** The capability offers Retry, or a request is pending or just failed. */
  visible: boolean;
  /** The API does not say yet whether Retry is possible. */
  checking: boolean;
  toast: CarouselRetryToast | null;
  dismissToast: () => void;
  retry: () => Promise<void>;
}

export type ShowCarouselRetryToast = (
  message: string,
  variant: CarouselRetryToast["variant"],
) => void;

/** A refusal's text, valid for the workflow state it answered. */
export interface CarouselRetryRefusal {
  message: string;
  stateKey: string;
}

export interface CarouselRetryRunDeps extends UseCarouselRetryOptions {
  capability: CarouselRetryCapability | null;
  queryClient: QueryClient;
  stateKey: string;
  inFlightRef: RefObject<boolean>;
  runWatchRef: RefObject<number | null>;
  translate: (key: string) => string;
  showToast: ShowCarouselRetryToast;
  setPending: (pending: boolean) => void;
  setRefusal: (refusal: CarouselRetryRefusal | null) => void;
}
