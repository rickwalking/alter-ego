"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonTextarea } from "@/components/atoms";
import { NEON_CYAN, TEXT_DIM } from "@/constants/neon";
import { WAY_OF_WORKING_MAX_CHARS } from "../constants";
import type { WayOfWorkingProps } from "../types";

/** "How they should work": closed until asked for, open when something is set. */
export function WayOfWorking({
  agent,
  form,
}: Readonly<WayOfWorkingProps>): React.ReactElement {
  const t = useTranslations("studioTeam");
  const id = useId();
  const [open, setOpen] = useState(agent.way_of_working !== "");
  return (
    <>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen(!open)}
        className="self-start text-xs underline-offset-4 hover:underline [@media(pointer:coarse)]:min-h-11"
        style={{ color: NEON_CYAN }}
      >
        {t("wayOfWorking", { name: agent.name })}
      </button>
      <div id={id} hidden={!open}>
        <NeonTextarea
          aria-label={t("wayOfWorking", { name: agent.name })}
          aria-describedby={`${id}-count`}
          placeholder={t(`examples.${agent.role}`)}
          maxLength={WAY_OF_WORKING_MAX_CHARS}
          disabled={form.saving}
          value={form.wayOfWorking}
          onChange={(event) => form.edit({ wayOfWorking: event.target.value })}
        />
        <p
          id={`${id}-count`}
          className="mt-1 text-right text-xs"
          style={{ color: TEXT_DIM }}
        >
          {t("count", {
            used: form.wayOfWorking.length,
            max: WAY_OF_WORKING_MAX_CHARS,
          })}
        </p>
      </div>
    </>
  );
}
