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
import {
  EDITORIAL_RUN_REFRESH_MS,
  EDITORIAL_RUN_USUAL_MAX_MS,
  EDITORIAL_RUN_USUAL_MS,
} from "@/constants/editorial-workflow";
import { useSingleFlight } from "@/lib/use-single-flight";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { AgentLine } from "./agent-line";
import { phaseBeingMade, runStatus, type RunText } from "./run-status";

const CLOCK_TICK_MS = 10_000;
const MINUTE_MS = 60_000;
const TICK_SECONDS = 10;
const CHECK = "check";

export interface CreateRunProgressBannerProps {
  state: EditorialWorkflowState;
  /** The decision taken on this page that started the run; null after a reload. */
  runningAction?: string | null;
  /** A returned promise keeps the button busy until it settles. */
  onCheckAgain: () => unknown;
  checkAgainDisabled?: boolean;
  /** Without its box, above a slide. */
  plain?: boolean;
}

function startOf(state: EditorialWorkflowState): number | null {
  if (typeof state.waiting_ahead === "number" || !state.run_started_at) {
    return null;
  }
  const started = new Date(state.run_started_at).getTime();
  return Number.isNaN(started) ? null : started;
}

interface RunClock {
  /** In milliseconds. */
  elapsed: number;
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
    elapsed,
    isSlow: elapsed >= usual,
  };
}

/** Read the state again while the box shows: no event tells the place in line. */
function useRefreshing(refresh: () => unknown): void {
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

/** How long ago the run started; nothing in its first seconds. */
function useTimeFact(): (elapsed: number) => string {
  const t = useTranslations("editorialWorkflow.runProgress");
  return (elapsed) => {
    if (elapsed >= MINUTE_MS) {
      return t("facts.time", { minutes: Math.floor(elapsed / MINUTE_MS) });
    }
    const ticks = Math.floor(elapsed / CLOCK_TICK_MS);
    return ticks > 0
      ? t("facts.seconds", { seconds: ticks * TICK_SECONDS })
      : "";
  };
}

export function CreateRunProgressBanner({
  state,
  runningAction,
  onCheckAgain,
  checkAgainDisabled = false,
  plain,
}: Readonly<CreateRunProgressBannerProps>): React.JSX.Element {
  useRefreshing(onCheckAgain);
  const checking = useSingleFlight();
  const t = useTranslations("editorialWorkflow.runProgress");
  const say = useSay();
  const timeFact = useTimeFact();

  const phase = phaseBeingMade(state, runningAction);
  const { role, line, fact } = runStatus(state, phase);
  const { elapsed, isSlow } = useRunClock(state, phase);
  const facts = [fact ? say(fact) : "", timeFact(elapsed)].filter(Boolean);
  const isWaiting = typeof state.waiting_ahead === "number";

  return (
    <AgentLine
      role={role}
      line={say(line)}
      facts={facts}
      working={!isWaiting}
      plain={plain}
      testId={isWaiting ? "run-waiting-banner" : "run-progress-banner"}
    >
      {isSlow ? (
        <div className="flex flex-wrap items-center gap-3 pt-1">
          <p>{t("slow")}</p>
          <NeonButton
            type="button"
            variant="outline"
            size="sm"
            onClick={() => {
              void checking.run(CHECK, () => Promise.resolve(onCheckAgain()));
            }}
            loading={checking.pending !== null}
            disabled={checkAgainDisabled}
          >
            {t("checkAgain")}
          </NeonButton>
        </div>
      ) : null}
    </AgentLine>
  );
}
