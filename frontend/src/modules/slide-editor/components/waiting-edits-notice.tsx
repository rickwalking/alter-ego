"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { useWaitingEdits } from "../hooks/use-slide-queries";
import type { WaitingEditsProps } from "../types";

/** Beside the approval: changes of the slide editor that approving leaves out. */
export function WaitingEditsNotice(
  props: Readonly<WaitingEditsProps>,
): React.ReactElement | null {
  const t = useTranslations("slideEditor.open");
  if (!useWaitingEdits(props)) {
    return null;
  }
  return (
    <div
      role="status"
      className="space-y-2 rounded-lg border border-[color:var(--color-neon-cyan-border-30)] p-3 text-sm"
    >
      <p>{t("waiting")}</p>
      <Link
        href={DASHBOARD_ROUTES.CREATE_EDITOR(props.projectId)}
        className="inline-block font-semibold text-neon-cyan underline"
      >
        {t("waitingLink")}
      </Link>
    </div>
  );
}
