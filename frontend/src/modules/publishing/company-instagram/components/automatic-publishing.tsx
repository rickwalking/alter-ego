"use client";

import { useTranslations } from "next-intl";
import { NeonSwitch } from "@/components/atoms/neon-switch";
import { useAutomaticPublishing } from "../hooks/use-company-instagram";
import { errorKey } from "../refusals";
import type { ConnectionProps } from "../types";

const ABOUT_ID = "automatic-about";

/** Whether approved carousels go out by themselves, and what that means. */
export function AutomaticPublishing({
  connection,
}: Readonly<ConnectionProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.automatic");
  const problems = useTranslations("companyInstagram.problems");
  const change = useAutomaticPublishing();
  return (
    <section
      aria-labelledby="automatic-publishing"
      className="flex flex-col gap-2 border-t border-[var(--color-border)] pt-6"
    >
      <div className="flex items-start justify-between gap-4">
        <h2 id="automatic-publishing" className="text-lg font-semibold">
          {t("title")}
        </h2>
        <NeonSwitch
          aria-label={t("title")}
          aria-describedby={ABOUT_ID}
          checked={connection.automatic}
          busy={change.isPending}
          disabled={connection.refusal !== null && !connection.automatic}
          onChange={(on) => change.mutate(on)}
        />
      </div>
      <div
        id={ABOUT_ID}
        className="flex max-w-[65ch] flex-col gap-2 text-sm text-text-muted"
      >
        <p>{t("about")}</p>
        <p>{t("before")}</p>
      </div>
      <p role="status" className="text-sm font-semibold">
        {t(connection.automatic ? "on" : "off")}
      </p>
      {change.error && (
        <p role="alert" className="text-sm text-neon-red">
          {problems(errorKey(change.error))}
        </p>
      )}
    </section>
  );
}
