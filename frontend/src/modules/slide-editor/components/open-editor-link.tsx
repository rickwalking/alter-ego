"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import type { OpenEditorLinkProps } from "../types";

/** The way from a carousel to its slides, once they are written. */
export function OpenEditorLink({
  projectId,
  ready,
}: Readonly<OpenEditorLinkProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.open");
  if (!ready) {
    return null;
  }
  return (
    <Link
      href={DASHBOARD_ROUTES.CREATE_EDITOR(projectId)}
      className="block rounded-lg border border-[color:var(--color-neon-cyan-border-30)] bg-bg-card p-4 hover:bg-neon-cyan-dim"
    >
      <span className="block text-sm font-semibold text-neon-cyan">
        {t("link")}
      </span>
      <span className="mt-1 block text-xs text-text-muted">
        {t("linkHint")}
      </span>
    </Link>
  );
}
