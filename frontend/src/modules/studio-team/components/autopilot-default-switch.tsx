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

/** Whether the studio's new carousels start with the autopilot on. */
export function AutopilotDefaultSwitch(): React.ReactElement | null {
  const t = useTranslations("studioTeam.autopilot");
  const id = useId();
  const name = useAgentName()(AUTOPILOT_ROLE);
  const stored = useAutopilotDefault();
  const turn = useTurnAutopilotDefault();
  if (!stored.data) {
    return null;
  }
  const isOn = stored.data.is_on;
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
