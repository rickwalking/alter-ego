"use client";

import Link from "next/link";
import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton, neonButtonVariants } from "@/components/atoms/neon-button";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { cn } from "@/lib/utils";
import { StudioTeamCard } from "@/modules/studio-team";

/** What to do after reading: start a carousel, or rename the agents here. */
export function Ending(): React.ReactElement {
  const t = useTranslations("meetTheTeam.end");
  const id = useId();
  const [renaming, setRenaming] = useState(false);
  return (
    <section>
      <h2 className="text-2xl font-bold text-text-primary">{t("title")}</h2>
      <div className="mt-5 flex flex-wrap items-center gap-3">
        <Link
          href={DASHBOARD_ROUTES.CREATE}
          className={cn(neonButtonVariants({ size: "lg" }), "no-underline")}
        >
          {t("create")}
        </Link>
        <NeonButton
          variant="outline"
          size="lg"
          aria-expanded={renaming}
          aria-controls={id}
          onClick={() => setRenaming(!renaming)}
        >
          {t("rename")}
        </NeonButton>
      </div>
      <p className="mt-3 text-sm text-text-muted">{t("renameHint")}</p>
      <div id={id} hidden={!renaming} className="mt-6 max-w-xl">
        {renaming ? <StudioTeamCard /> : null}
      </div>
    </section>
  );
}
