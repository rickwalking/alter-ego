"use client";

/**
 * Who works on the carousel now, on every step while its run is in progress.
 *
 * Shows the portrait and the name of the person, one line in their words, and the
 * facts that are known. While the step waits for its turn it says how many are ahead.
 * A run that takes longer than its step usually does offers to read the state again
 * (the backend ends runs that are really dead), so the page is never stuck.
 */

import { useEffect, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NEON_BORDER_FOCUS, NEON_CYAN_DIM, TEXT } from "@/constants/neon";
import {
  EDITORIAL_RUN_REFRESH_MS,
  EDITORIAL_RUN_USUAL_MAX_MS,
  EDITORIAL_RUN_USUAL_MS,
} from "@/constants/editorial-workflow";
import { AgentFace, useAgentName } from "@/modules/studio-team";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { phaseBeingMade, runStatus, type RunText } from "./run-status";

const CLOCK_TICK_MS = 10_000;
const MINUTE_MS = 60_000;

export interface CreateRunProgressBannerProps {
  state: EditorialWorkflowState;
  /** The decision taken on this page that started the run; null after a reload. */
  runningAction?: string | null;
  onCheckAgain: () => void;
  checkAgainDisabled?: boolean;
}

function startOf(state: EditorialWorkflowState): number | null {
  if (typeof state.waiting_ahead === "number" || !state.run_started_at) {
    return null;
  }
  const started = new Date(state.run_started_at).getTime();
  return Number.isNaN(started) ? null : started;
}

interface RunClock {
  minutes: number;
  /** Past the time its step usually takes. */
  isSlow: boolean;
}

/** How long the run has been going; zero when its start is not known. */
function useRunClock(
  state: EditorialWorkflowState,
  phase: string | null,
): RunClock {
  const [now, setNow] = useState<number>(() => Date.now());
  useEffect(() => {
    const interval = window.setInterval(() => {
      setNow(Date.now());
    }, CLOCK_TICK_MS);
    return () => {
      window.clearInterval(interval);
    };
  }, []);
  const elapsed = Math.max(0, now - (startOf(state) ?? now));
  const usual =
    EDITORIAL_RUN_USUAL_MS[phase ?? ""] ?? EDITORIAL_RUN_USUAL_MAX_MS;
  return {
    minutes: Math.floor(elapsed / MINUTE_MS),
    isSlow: elapsed >= usual,
  };
}

/** Read the state again while the box shows: no event tells the place in line. */
function useRefreshing(refresh: () => void): void {
  const latest = useRef(refresh);
  useEffect(() => {
    latest.current = refresh;
  }, [refresh]);
  useEffect(() => {
    latest.current();
    const interval = window.setInterval(() => {
      latest.current();
    }, EDITORIAL_RUN_REFRESH_MS);
    return () => {
      window.clearInterval(interval);
    };
  }, []);
}

/** Says a text, naming its slides the way the language lists things. */
function useSay(): (text: RunText) => string {
  const t = useTranslations("editorialWorkflow.runProgress");
  const locale = useLocale();
  return ({ key, values, slides }) => {
    if (!slides) {
      return t(key, values);
    }
    const names = new Intl.ListFormat(locale).format(slides.map(String));
    return t(key, { ...values, slides: names });
  };
}

export function CreateRunProgressBanner({
  state,
  runningAction,
  onCheckAgain,
  checkAgainDisabled = false,
}: Readonly<CreateRunProgressBannerProps>): React.JSX.Element {
  useRefreshing(onCheckAgain);
  const t = useTranslations("editorialWorkflow.runProgress");
  const roleName = useTranslations("studioTeam.roles");
  const agentName = useAgentName();
  const say = useSay();

  const phase = phaseBeingMade(state, runningAction);
  const { role, line, fact } = runStatus(state, phase);
  const name = agentName(role) ?? roleName(role);
  const { minutes, isSlow } = useRunClock(state, phase);
  const facts = [
    fact ? say(fact) : "",
    minutes > 0 ? t("facts.time", { minutes }) : "",
  ].filter(Boolean);
  const isWaiting = typeof state.waiting_ahead === "number";

  return (
    <div
      className="flex gap-4 rounded-md border p-4 text-sm"
      style={{
        background: NEON_CYAN_DIM,
        borderColor: NEON_BORDER_FOCUS,
        color: TEXT,
      }}
      data-testid={isWaiting ? "run-waiting-banner" : "run-progress-banner"}
    >
      <AgentFace
        key={role}
        role={role}
        name={name}
        large
        working={!isWaiting}
      />
      <div className="min-w-0 flex-1 space-y-1">
        <div role="status">
          <p className="font-semibold">{name}</p>
          <p className="break-words text-base">{say(line)}</p>
        </div>
        {facts.length > 0 ? (
          <p className="tabular-nums opacity-80" data-testid="run-facts">
            {facts.join(" · ")}
          </p>
        ) : null}
        {isSlow ? (
          <div className="flex flex-wrap items-center gap-3 pt-1">
            <p>{t("slow")}</p>
            <NeonButton
              type="button"
              variant="outline"
              size="sm"
              onClick={onCheckAgain}
              disabled={checkAgainDisabled}
            >
              {t("checkAgain")}
            </NeonButton>
          </div>
        ) : null}
      </div>
    </div>
  );
}
