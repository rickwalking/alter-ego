"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonSwitch } from "@/components/atoms";
import { NEON_AMBER, NEON_RED, TEXT_DIM } from "@/constants/neon";
import { ApiError } from "@/lib/api-client";
import type { AutopilotState, CarouselAutopilot } from "@/schemas/autopilot";
import {
  useCarouselAutopilot,
  useTurnCarouselAutopilot,
} from "../hooks/use-autopilot";
import type { CarouselAutopilotSwitchProps } from "../types";
import { AutopilotSkeleton } from "./studio-team-skeleton";

const SKELETON_LINES = 2;

const NO_DETAIL = "none";
const WITHOUT_SWITCH: ReadonlySet<AutopilotState> = new Set([
  "finished",
  "owner",
]);

const NOT_ALLOWED = "company_autopilot_not_allowed";

/** Whether the owner of the studio did not allow the company the autopilot. */
function isNotAllowed(error: Error): boolean {
  return error instanceof ApiError && error.code === NOT_ALLOWED;
}

/** The state in words, with why it stopped. */
function StateText({
  id,
  shown,
}: Readonly<{ id: string; shown: CarouselAutopilot }>): React.ReactElement {
  const t = useTranslations("studioTeam.autopilot");
  return (
    <div id={id} role="status" className="min-w-0 flex-1 text-xs leading-5">
      <p style={{ color: shown.reason ? NEON_AMBER : TEXT_DIM }}>
        {t(`states.${shown.state}`)}
      </p>
      {shown.reason && (
        <p className="mt-1 break-words">
          {t(`reasons.${shown.reason}`, { detail: shown.detail || NO_DETAIL })}
        </p>
      )}
    </div>
  );
}

/** Lets the team go on by itself for this carousel, and says what it does. */
export function CarouselAutopilotSwitch({
  carousel,
  name,
}: Readonly<CarouselAutopilotSwitchProps>): React.ReactElement {
  const t = useTranslations("studioTeam.autopilot");
  const id = useId();
  const autopilot = useCarouselAutopilot(carousel);
  const turn = useTurnCarouselAutopilot(carousel.id);
  const shown = autopilot.data;
  if (autopilot.isError && !shown) {
    return (
      <p role="alert" className="pb-3 text-xs">
        {t("loadFailed")}
      </p>
    );
  }
  if (!shown) {
    return (
      <div className="pb-3">
        <AutopilotSkeleton lines={SKELETON_LINES} />
      </div>
    );
  }
  return (
    <div className="pb-3">
      <div className="flex items-start gap-3">
        <StateText id={id} shown={shown} />
        {!WITHOUT_SWITCH.has(shown.state) && (
          <NeonSwitch
            aria-label={`${name}: ${t("switchLabel")}`}
            aria-describedby={id}
            checked={shown.state !== "off"}
            busy={turn.isPending}
            onChange={(isOn) => turn.mutate(isOn)}
          />
        )}
      </div>
      {turn.isError && (
        <p role="alert" className="mt-1 text-xs" style={{ color: NEON_RED }}>
          {t(isNotAllowed(turn.error) ? "notAllowed" : "saveFailed")}
        </p>
      )}
    </div>
  );
}
