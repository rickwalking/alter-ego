/** Editorial carousel workflow hook with SSE updates. */

import { useCallback, useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { API_ENDPOINTS, HTTP_METHODS, HTTP_STATUS } from "@/constants/api";
import { EDITORIAL_REVIEW_ACTIONS } from "@/constants/blog-ai";
import {
  EDITORIAL_PHASE_BRIEF,
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_TRANSPORT_MODE,
  type EditorialWorkflowTransportMode,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/editorial/workspace/types-ai";
import { authenticatedFetch } from "@/lib/authenticated-fetch";
import {
  appendUniquePhase,
  readApiError,
} from "./use-editorial-workflow-utils";
import { useDrawnRefresh } from "./use-drawn-refresh";
import {
  useEditorialWorkflowResume,
  type EditorialReviseOptions,
} from "./use-editorial-workflow-resume";
import { useEditorialWorkflowSse } from "./use-editorial-workflow-sse";
import type {
  RecordedResume,
  StartFailures,
  StartWorkflowDeps,
  WorkflowCore,
  StartWorkflowInput,
  UseEditorialWorkflowOptions,
} from "./types";

export type { EditorialReviseOptions };

/**
 * An edits-only revise carries what the reviewer changed by hand (slide
 * edits, sources taken out) and no feedback. Its callers fire and
 * forget it, so a rejection would surface as an uncaught page error; the
 * failure is already shown through the hook's translated ``error``.
 */
function isEditsOnlyRevise(
  feedback: string,
  options?: EditorialReviseOptions,
): boolean {
  const changes =
    options?.editedLocalizedSlides ?? options?.removedSources ?? [];
  return !feedback.trim() && changes.length > 0;
}

/** The action that started the running phase, or null when unknown. */
function resolveRunningAction(
  state: EditorialWorkflowState | null,
  lastResume: RecordedResume | null,
): string | null {
  if (
    state?.phase_status !== WORKFLOW_PHASE_STATUS.IN_PROGRESS ||
    lastResume?.phase !== state.current_phase
  ) {
    return null;
  }
  return lastResume.action;
}

/** GET the workflow state; null when it does not exist or the read failed. */
async function fetchWorkflowState(
  projectId: string,
): Promise<EditorialWorkflowState | null> {
  try {
    const response = await authenticatedFetch(
      API_ENDPOINTS.CAROUSEL_WORKFLOW_STATE(projectId),
    );
    if (response.status === HTTP_STATUS.NOT_FOUND || !response.ok) {
      return null;
    }
    return (await response.json()) as EditorialWorkflowState;
  } catch {
    return null;
  }
}

/** Every decision raises the version, so a lower one was read before the last decision. */
function newest(
  known: EditorialWorkflowState | null,
  read: EditorialWorkflowState,
): EditorialWorkflowState {
  const isOlder =
    known !== null &&
    known.project_id === read.project_id &&
    (read.lock_version ?? 0) < (known.lock_version ?? 0);
  return isOlder ? known : read;
}

/** Store a server state and record its phase in the phase timeline. */
function adoptState(
  workflowState: EditorialWorkflowState,
  {
    setState,
    setPhaseEvents,
  }: Pick<StartWorkflowDeps, "setState" | "setPhaseEvents">,
): void {
  setState((known) => newest(known, workflowState));
  if (workflowState.current_phase) {
    setPhaseEvents((prev) =>
      appendUniquePhase(prev, workflowState.current_phase),
    );
  }
}

/**
 * What is known from the click on: the research is being made. The API has no state
 * before it ends, and what the run tells meanwhile is added to this one.
 */
function startingState(projectId: string): EditorialWorkflowState {
  return {
    project_id: projectId,
    current_phase: EDITORIAL_PHASE_BRIEF,
    phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS,
    research_findings: [],
    outline: [],
    slide_drafts: [],
    status: "draft",
    run_started_at: new Date().toISOString(),
    run_phase: EDITORIAL_PHASES.RESEARCH,
  };
}

/** A start that failed before the API had any state leaves the page as it was. */
function withoutStart(
  state: EditorialWorkflowState | null,
): EditorialWorkflowState | null {
  return state?.current_phase === EDITORIAL_PHASE_BRIEF ? null : state;
}

/** The API's answer when the mode must cite sources and none was given. */
const SOURCES_REQUIRED_DETAIL = "outline_sources_required";

async function postWorkflowStart(
  projectId: string,
  input: StartWorkflowInput,
  failures: StartFailures,
): Promise<EditorialWorkflowState> {
  const response = await authenticatedFetch(
    API_ENDPOINTS.CAROUSEL_WORKFLOW_START(projectId),
    {
      method: HTTP_METHODS.POST,
      body: JSON.stringify({
        topic: input.topic,
        audience: input.audience,
        brief: input.brief,
        sources: input.sources,
        persona_id: input.personaId,
      }),
    },
  );
  if (!response.ok) {
    const detail = await readApiError(response, failures.other);
    throw new Error(
      detail === SOURCES_REQUIRED_DETAIL ? failures.noSources : detail,
    );
  }
  return (await response.json()) as EditorialWorkflowState;
}

/** Start the workflow; on failure show the error and re-read the state. */
function useStartWorkflow(
  deps: StartWorkflowDeps,
): (input: StartWorkflowInput) => Promise<EditorialWorkflowState> {
  const { projectId, translateError: t, workflowStateRef, refreshState } = deps;
  const { setState, setPhaseEvents, setLoading, setError } = deps;
  return useCallback(
    async (input: StartWorkflowInput): Promise<EditorialWorkflowState> => {
      setLoading(true);
      setError(null);
      setState((known) => known ?? startingState(projectId));
      try {
        const workflowState = await postWorkflowStart(projectId, input, {
          noSources: t("sourcesRequired"),
          other: t("startFailed"),
        });
        adoptState(workflowState, { setState, setPhaseEvents });
        workflowStateRef.current = workflowState;
        return workflowState;
      } catch (err) {
        const message = err instanceof Error ? err.message : t("startUnknown");
        setError(message);
        if (!(await refreshState())) {
          setState(withoutStart);
        }
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [
      projectId,
      refreshState,
      t,
      workflowStateRef,
      setState,
      setPhaseEvents,
      setLoading,
      setError,
    ],
  );
}

type ResumeFn = ReturnType<typeof useEditorialWorkflowResume>["resume"];

/** Approve / revise, remembering which action started the run. */
function reviewActions(
  resume: ResumeFn,
  state: EditorialWorkflowState | null,
  setLastResume: (value: RecordedResume) => void,
) {
  const phase = state?.current_phase ?? "";
  return {
    approve: (reviseOptions?: EditorialReviseOptions) => {
      setLastResume({ action: EDITORIAL_REVIEW_ACTIONS.APPROVE, phase });
      return resume(EDITORIAL_REVIEW_ACTIONS.APPROVE, undefined, reviseOptions);
    },
    revise: (
      feedback: string,
      reviseOptions?: EditorialReviseOptions,
    ): Promise<EditorialWorkflowState | null> => {
      setLastResume({ action: EDITORIAL_REVIEW_ACTIONS.REVISE, phase });
      const pending = resume(
        EDITORIAL_REVIEW_ACTIONS.REVISE,
        feedback,
        reviseOptions,
      );
      return isEditsOnlyRevise(feedback, reviseOptions)
        ? pending.catch(() => null)
        : pending;
    },
  };
}

/** The hook's own state plus the GET that refreshes it. */
function useWorkflowCore(projectId: string): WorkflowCore {
  const [state, setState] = useState<EditorialWorkflowState | null>(null);
  const [phaseEvents, setPhaseEvents] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [transportMode, setTransportMode] =
    useState<EditorialWorkflowTransportMode>(
      EDITORIAL_WORKFLOW_TRANSPORT_MODE.SSE,
    );
  const refreshState =
    useCallback(async (): Promise<EditorialWorkflowState | null> => {
      const workflowState = await fetchWorkflowState(projectId);
      if (workflowState) {
        adoptState(workflowState, { setState, setPhaseEvents });
      }
      return workflowState;
    }, [projectId]);
  return {
    state,
    setState,
    phaseEvents,
    setPhaseEvents,
    loading,
    setLoading,
    error,
    setError,
    transportMode,
    setTransportMode,
    refreshState,
  };
}

/**
 * A project that never started its workflow has no state
 * (GET answers 404); callers that know this skip the request.
 * True until the first answer is there.
 */
function useInitialRefresh(
  initialFetch: boolean,
  refreshState: () => Promise<unknown>,
): boolean {
  const [asked, setAsked] = useState(false);
  useEffect(() => {
    if (!initialFetch) {
      return;
    }
    void refreshState().finally(() => setAsked(true));
  }, [initialFetch, refreshState]);
  return initialFetch && !asked;
}

/**
 * Records which review action started the current run, and on which phase, so
 * the running banner names the phase that is really running.
 */
export function useEditorialWorkflow(
  projectId: string,
  options?: UseEditorialWorkflowOptions,
) {
  const t = useTranslations("editorialWorkflow.errors");
  const core = useWorkflowCore(projectId);
  const { state, refreshState } = core;
  const [lastResume, setLastResume] = useState<RecordedResume | null>(null);
  const sse = useEditorialWorkflowSse({
    ...core,
    projectId,
    sseEnabled: Boolean(state?.current_phase),
  });
  const asking = useInitialRefresh(options?.initialFetch ?? true, refreshState);
  useDrawnRefresh({ ...core, projectId, read: fetchWorkflowState });
  const { workflowStateRef } = sse;
  const { resume } = useEditorialWorkflowResume({
    ...core,
    ...sse,
    projectId,
    lockVersion: state?.lock_version,
    translateError: t,
  });
  const start = useStartWorkflow({
    ...core,
    projectId,
    translateError: t,
    workflowStateRef,
  });

  return {
    state,
    /** The step the carousel is at is still being asked for. */
    settling: asking && state === null,
    phaseEvents: core.phaseEvents,
    loading: core.loading,
    error: core.error,
    transportMode: core.transportMode,
    reconnectLiveUpdates: sse.reconnectLiveUpdates,
    start,
    resume,
    refreshState,
    ...reviewActions(resume, state, setLastResume),
    runningAction: resolveRunningAction(state, lastResume),
    awaitingHumanReview:
      state?.phase_status === WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    hasActiveWorkflow: Boolean(state?.current_phase),
  };
}
