"use client";

import { useTranslations } from "next-intl";
import { NeonButton, NeonInput } from "@/components/atoms";
import { NEON_GREEN, NEON_RED, TEXT_DIM, withAlpha } from "@/constants/neon";
import { NAME_MAX_CHARS, ROLE_COLORS } from "../constants";
import { useStudioAgentForm } from "../hooks/use-studio-agent-form";
import type { StudioAgentRowProps } from "../types";
import { WayOfWorking } from "./way-of-working";

/** One member: the name to change, their step and how they should work. */
export function StudioAgentRow({
  agent,
  children,
}: Readonly<StudioAgentRowProps>): React.ReactElement {
  const t = useTranslations("studioTeam");
  const form = useStudioAgentForm(agent);
  const role = t(`roles.${agent.role}`);
  const color = ROLE_COLORS[agent.role];
  return (
    <li>
      <form
        className="flex flex-col gap-2 py-3"
        onSubmit={(event) => {
          event.preventDefault();
          form.save();
        }}
      >
        <div className="flex items-center gap-3">
          <span
            aria-hidden="true"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold"
            style={{ color, background: withAlpha(color, 0.15) }}
          >
            {agent.name.charAt(0).toUpperCase()}
          </span>
          <div className="min-w-0 flex-1">
            <NeonInput
              aria-label={t("nameOf", { role })}
              className="h-8 border-transparent bg-transparent px-1 py-0 font-semibold hover:border-[var(--color-neon-input-border)]"
              placeholder={agent.default_name}
              maxLength={NAME_MAX_CHARS}
              autoComplete="off"
              disabled={form.saving}
              value={form.name}
              onChange={(event) => form.edit({ name: event.target.value })}
            />
            <p className="px-1 text-xs" style={{ color: TEXT_DIM }}>
              {role}
            </p>
          </div>
        </div>
        {agent.takes_instructions && <WayOfWorking agent={agent} form={form} />}
        {form.changed && (
          <NeonButton
            type="submit"
            size="sm"
            className="self-end"
            loading={form.saving}
          >
            {t("save")}
          </NeonButton>
        )}
        <p role="status" className="text-xs empty:hidden">
          {form.saved && (
            <span style={{ color: NEON_GREEN }}>{t("saved")}</span>
          )}
          {form.failed && (
            <span style={{ color: NEON_RED }}>{t("saveFailed")}</span>
          )}
        </p>
      </form>
      {children}
    </li>
  );
}
