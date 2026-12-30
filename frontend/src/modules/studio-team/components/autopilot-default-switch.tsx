"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonSwitch } from "@/components/atoms";
import { NEON_RED, TEXT_DIM } from "@/constants/neon";
import { AUTOPILOT_ROLE } from "../constants";
import {
  useAutopilotDefault,
  useTurnAutopilotDefault,
} from "../hooks/use-autopilot";
import { useAgentName } from "../hooks/use-studio-team";
import { AutopilotSkeleton } from "./studio-team-skeleton";

const SKELETON_LINES = 4;

/** Whether new carousels start with the autopilot on; nothing where it is not allowed. */
export function AutopilotDefaultSwitch(): React.ReactElement | null {
  const t = useTranslations("studioTeam.autopilot");
  const id = useId();
  const name = useAgentName()(AUTOPILOT_ROLE);
  const stored = useAutopilotDefault();
  const turn = useTurnAutopilotDefault();
  if (stored.isPending) {
    return <AutopilotSkeleton lines={SKELETON_LINES} />;
  }
  if (!stored.data) {
    return (
      <p role="alert" className="text-xs">
        {t("loadFailed")}
      </p>
    );
  }
  const { is_on: isOn, is_allowed: isAllowed } = stored.data;
  if (!isAllowed) {
    return null;
  }
  return (
    <div>
      <div className="flex items-start gap-4">
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold">
            {name ? t("defaultName", { name }) : t("nameless")}
          </p>
          <p
            id={id}
            role="status"
            className="mt-1 max-w-[52ch] text-xs leading-5"
            style={{ color: TEXT_DIM }}
          >
            {t(isOn ? "defaultOn" : "defaultOff")}
          </p>
        </div>
        <NeonSwitch
          aria-label={t("defaultLabel")}
          aria-describedby={id}
          checked={isOn}
          busy={turn.isPending}
          onChange={(next) => turn.mutate(next)}
        />
      </div>
      {turn.isError && (
        <p role="alert" className="mt-1 text-xs" style={{ color: NEON_RED }}>
          {t("saveFailed")}
        </p>
      )}
    </div>
  );
}
