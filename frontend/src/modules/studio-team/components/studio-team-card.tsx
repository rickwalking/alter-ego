"use client";

import { useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms";
import { BG_CARD, NEON_CARD_BORDER, TEXT_DIM } from "@/constants/neon";
import { useStudioTeam } from "../hooks/use-studio-team";
import { StudioAgentRow } from "./studio-agent-row";

/** Who does each step of the studio's carousels. */
export function StudioTeamCard(): React.ReactElement {
  const t = useTranslations("studioTeam");
  const team = useStudioTeam();
  return (
    <section
      aria-label={t("title")}
      className="rounded-lg p-5"
      style={{ background: BG_CARD, border: `1px solid ${NEON_CARD_BORDER}` }}
    >
      <h3 className="text-sm font-bold">{t("title")}</h3>
      <p className="mt-1 text-xs" style={{ color: TEXT_DIM }}>
        {t("intro")}
      </p>
      {team.isPending && <NeonSpinner size="sm" />}
      {team.isError && (
        <p role="alert" className="mt-3 text-xs">
          {t("loadFailed")}
        </p>
      )}
      <ul className="mt-2 divide-y divide-[var(--color-neon-input-border)]">
        {team.data?.map((agent) => (
          <StudioAgentRow key={agent.role} agent={agent} />
        ))}
      </ul>
    </section>
  );
}
