"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseQueryResult,
} from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { HTTP_STATUS } from "@/constants/api";
import {
  QUEUE_STATUS,
  REPROCESS_POLL_INTERVAL_MS,
  REPROCESS_REFUSAL_CODES,
  WORKFLOW_BOARD_POLL_INTERVAL_MS,
} from "@/constants/workflow";
import { ApiError } from "@/lib/api-client";
import { generationLogKey } from "@/modules/editorial/workspace/hooks/use-generation-log";
import type {
  CarouselReprocessCapability,
  ManualReprocessResponse,
} from "@/schemas/carousel-reprocess";
import {
  fetchCarouselReprocessCapability,
  postCarouselReprocess,
} from "./carousel-reprocess-requests";
import type {
  CarouselReprocessActionState,
  CarouselReprocessErrorDeps,
  CarouselReprocessRequest,
  CarouselReprocessRunDeps,
  CarouselReprocessStanding,
  CarouselReprocessState,
  UseCarouselReprocessOptions,
} from "./types";

const ACTIVE_STATUSES: ReadonlySet<string> = new Set([
  QUEUE_STATUS.QUEUED,
  QUEUE_STATUS.RUNNING,
  QUEUE_STATUS.RETRY_WAIT,
]);
const MIN_LOCK_VERSION = 1;
export const carouselReprocessKeys = {
  detail: (projectId: string) => ["carousel-reprocess", projectId] as const,
};

function isStatus(error: unknown, status: number): boolean {
  return error instanceof ApiError && error.status === status;
}

function isActive(
  capability: CarouselReprocessCapability | null,
): capability is CarouselReprocessCapability {
  return Boolean(capability?.status && ACTIVE_STATUSES.has(capability.status));
}

/** `isWaited` tells that a person waits for what the queue says. */
function queryPollInterval(
  capability: CarouselReprocessCapability | null,
  error: unknown,
  isWaited: boolean,
): number | false {
  let interval: number | false = false;
  if (!isStatus(error, HTTP_STATUS.FORBIDDEN) && isActive(capability)) {
    interval =
      capability.stuck_kind === null && !isWaited
        ? WORKFLOW_BOARD_POLL_INTERVAL_MS
        : REPROCESS_POLL_INTERVAL_MS;
  }
  return interval;
}

function isAskedRun(
  capability: CarouselReprocessCapability | null,
  runId: string | null,
): boolean {
  return runId !== null && capability?.run_id === runId;
}

function refusalCode(error: unknown): string | null {
  if (
    !isStatus(error, HTTP_STATUS.CONFLICT) ||
    !(error instanceof ApiError) ||
    typeof error.detail !== "string" ||
    !REPROCESS_REFUSAL_CODES.has(error.detail)
  ) {
    return null;
  }
  return error.detail;
}

function acceptedCapability(
  response: ManualReprocessResponse,
  previous: CarouselReprocessCapability | undefined,
): CarouselReprocessCapability {
  return {
    can_reprocess: false,
    refusal_code: null,
    stuck_kind: response.stuck_kind,
    run_id: response.run_id,
    status: response.status,
    last_phase: previous?.last_phase ?? null,
    last_error_code: response.last_error_code,
    position: response.position,
    eta_seconds: response.eta_seconds,
    lock_version: response.lock_version,
  };
}

async function refreshAfterChange(
  refreshWorkflow: () => Promise<unknown>,
): Promise<void> {
  try {
    await refreshWorkflow();
  } catch {
    return;
  }
}

function hasExpectedVersion(version: number | undefined): version is number {
  return version !== undefined && version >= MIN_LOCK_VERSION;
}

function errorMessage(
  error: unknown,
  translate: CarouselReprocessErrorDeps["translate"],
): string {
  if (isStatus(error, HTTP_STATUS.FORBIDDEN)) {
    return translate("errors.forbidden");
  }
  const refusal = refusalCode(error);
  if (refusal) return translate(`refusals.${refusal}`);
  return translate("errors.actionFailed");
}

async function handleReprocessError(
  error: unknown,
  deps: CarouselReprocessErrorDeps,
): Promise<void> {
  deps.setActionError(errorMessage(error, deps.translate));
  if (!isStatus(error, HTTP_STATUS.CONFLICT)) return;
  await deps.queryClient.invalidateQueries({
    queryKey: carouselReprocessKeys.detail(deps.projectId),
  });
  await refreshAfterChange(deps.refreshWorkflow);
}

function canStart(
  current: CarouselReprocessCapability | null,
  deps: CarouselReprocessRunDeps,
): current is CarouselReprocessCapability {
  return (
    !deps.inFlightRef.current && deps.enabled && current?.can_reprocess === true
  );
}

async function runCarouselReprocess(
  deps: CarouselReprocessRunDeps,
): Promise<void> {
  const key = carouselReprocessKeys.detail(deps.projectId);
  const current =
    deps.queryClient.getQueryData<CarouselReprocessCapability>(key) ??
    deps.capability;
  if (!canStart(current, deps)) return;
  const version = current.lock_version ?? deps.fallbackExpectedVersion;
  if (!hasExpectedVersion(version)) return;
  deps.inFlightRef.current = true;
  deps.setPending(true);
  deps.setActionError(null);
  try {
    const response = await deps.mutateAsync({
      expectedVersion: version,
      runId: current.run_id,
    });
    deps.markProgressRequested(response.run_id);
  } catch (error: unknown) {
    await handleReprocessError(error, deps);
  } finally {
    deps.inFlightRef.current = false;
    deps.setPending(false);
  }
}

function useGenerationLogPollRefresh(
  projectId: string,
  dataUpdatedAt: number,
): void {
  const queryClient = useQueryClient();
  const previousUpdate = useRef(dataUpdatedAt);
  const hasData = useRef(dataUpdatedAt > 0);
  useEffect(() => {
    if (dataUpdatedAt === 0 || previousUpdate.current === dataUpdatedAt) {
      return;
    }
    previousUpdate.current = dataUpdatedAt;
    if (!hasData.current) {
      hasData.current = true;
      return;
    }
    void queryClient.invalidateQueries({
      queryKey: generationLogKey(projectId),
    });
  }, [dataUpdatedAt, projectId, queryClient]);
}

/** A finished answer is not polled, so ask again once the carousel moves on. */
function useRefreshOnNewVersion(
  projectId: string,
  version: number | undefined,
): void {
  const queryClient = useQueryClient();
  const previous = useRef(version);
  useEffect(() => {
    if (version === undefined || previous.current === version) return;
    const first = previous.current === undefined;
    previous.current = version;
    if (first) return;
    void queryClient.invalidateQueries({
      queryKey: carouselReprocessKeys.detail(projectId),
    });
  }, [projectId, queryClient, version]);
}

/** The queue ends a broken run a moment after the carousel says so. */
function useAskAgainOnFailure(projectId: string, failed: boolean): void {
  const queryClient = useQueryClient();
  const before = useRef(failed);
  useEffect(() => {
    if (failed && !before.current) {
      void queryClient.invalidateQueries({
        queryKey: carouselReprocessKeys.detail(projectId),
      });
    }
    before.current = failed;
  }, [failed, projectId, queryClient]);
}

function useReprocessQuery(
  { projectId, enabled, failed = false }: UseCarouselReprocessOptions,
  progressRunId: string | null,
): UseQueryResult<CarouselReprocessCapability> {
  return useQuery({
    queryKey: carouselReprocessKeys.detail(projectId),
    queryFn: (): Promise<CarouselReprocessCapability> =>
      fetchCarouselReprocessCapability(projectId),
    enabled,
    retry: false,
    refetchInterval: ({ state }): number | false =>
      queryPollInterval(
        state.data ?? null,
        state.error,
        failed || isAskedRun(state.data ?? null, progressRunId),
      ),
    refetchOnWindowFocus: false,
  });
}

function useReprocessMutation(
  projectId: string,
  queryClient: ReturnType<typeof useQueryClient>,
  refreshWorkflow: () => Promise<unknown>,
): (input: CarouselReprocessRequest) => Promise<ManualReprocessResponse> {
  const { mutateAsync } = useMutation({
    mutationFn: (
      input: CarouselReprocessRequest,
    ): Promise<ManualReprocessResponse> =>
      postCarouselReprocess(projectId, input),
    onSuccess: async (response): Promise<void> => {
      const key = carouselReprocessKeys.detail(projectId);
      const previous =
        queryClient.getQueryData<CarouselReprocessCapability>(key);
      queryClient.setQueryData(key, acceptedCapability(response, previous));
      await refreshAfterChange(refreshWorkflow);
    },
  });
  return mutateAsync;
}

function useReprocessAction(
  options: UseCarouselReprocessOptions,
  capability: CarouselReprocessCapability | null,
  markProgressRequested: (runId: string) => void,
): CarouselReprocessActionState {
  const { projectId, enabled, fallbackExpectedVersion, refreshWorkflow } =
    options;
  const t = useTranslations("workflow.reprocess");
  const queryClient = useQueryClient();
  const inFlightRef = useRef(false);
  const [pending, setPending] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const mutateAsync = useReprocessMutation(
    projectId,
    queryClient,
    refreshWorkflow,
  );
  const expectedVersion = capability?.lock_version ?? fallbackExpectedVersion;
  const canSubmit =
    enabled &&
    capability?.can_reprocess === true &&
    hasExpectedVersion(expectedVersion);
  const reprocess = useCallback(
    (): Promise<void> =>
      runCarouselReprocess({
        ...options,
        capability,
        queryClient,
        inFlightRef,
        setPending,
        markProgressRequested,
        setActionError,
        mutateAsync,
        translate: t,
      }),
    [capability, markProgressRequested, mutateAsync, options, queryClient, t],
  );
  return { pending, canSubmit, actionError, reprocess };
}

/** The last answer of the queue; none for a person who may not ask. */
function readCapability({
  data,
  error,
}: UseQueryResult<CarouselReprocessCapability>): CarouselReprocessCapability | null {
  return isStatus(error, HTTP_STATUS.FORBIDDEN) ? null : (data ?? null);
}

/** What the queue says of the run, of the one asked for here and of a broken one. */
function useRunStanding(
  options: UseCarouselReprocessOptions,
  progressRunId: string | null,
): CarouselReprocessStanding {
  const t = useTranslations("workflow.reprocess");
  const { projectId } = options;
  const isWaiting = options.enabled && options.failed === true;
  const query = useReprocessQuery(options, progressRunId);
  useAskAgainOnFailure(projectId, isWaiting);
  useGenerationLogPollRefresh(projectId, query.dataUpdatedAt);
  useRefreshOnNewVersion(projectId, options.fallbackExpectedVersion);
  const forbidden = isStatus(query.error, HTTP_STATUS.FORBIDDEN);
  const capability = readCapability(query);
  const active = isActive(capability);
  const asked = isAskedRun(capability, progressRunId);
  return {
    capability,
    forbidden,
    loadError: query.isError && !forbidden ? t("errors.loadFailed") : null,
    progressVisible: asked && active,
    failedAgain: asked && !active,
    checking: isWaiting && (query.isFetching || active),
  };
}

/** Owner/admin recovery capability, one idempotent POST, and active-run polling. */
export function useCarouselReprocess(
  options: UseCarouselReprocessOptions,
): CarouselReprocessState {
  const [progressRunId, setProgressRunId] = useState<string | null>(null);
  const { loadError, ...standing } = useRunStanding(options, progressRunId);
  const action = useReprocessAction(
    options,
    standing.capability,
    setProgressRunId,
  );
  return {
    ...standing,
    pending: action.pending,
    canSubmit: action.canSubmit,
    error: action.actionError ?? loadError,
    reprocess: action.reprocess,
  };
}
