"use client";

import Link from "next/link";
import { useId, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { useTranslations } from "next-intl";
import { NeonButton, neonButtonVariants } from "@/components/atoms/neon-button";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { REDUCED_MOTION_QUERY, useMediaQuery } from "@/lib/use-media-query";
import { cn } from "@/lib/utils";
import { StudioTeamCard } from "@/modules/studio-team";

/** What to do after reading: start a carousel, or rename the agents here. */
export function Ending(): React.ReactElement {
  const t = useTranslations("meetTheTeam.end");
  const id = useId();
  const card = useRef<HTMLDivElement>(null);
  const [renaming, setRenaming] = useState(false);
  const reducedMotion = useMediaQuery(REDUCED_MOTION_QUERY);

  /** Opens or closes the names. The card has to be shown before it can take the focus. */
  const toggle = (): void => {
    flushSync(() => setRenaming(!renaming));
    if (renaming) return;
    card.current?.focus({ preventScroll: true });
    card.current?.scrollIntoView({
      behavior: reducedMotion ? "auto" : "smooth",
      block: "start",
    });
  };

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
          onClick={toggle}
        >
          {t("rename")}
        </NeonButton>
      </div>
      <p className="mt-3 text-sm text-text-muted">{t("renameHint")}</p>
      <div
        ref={card}
        id={id}
        role="group"
        aria-label={t("rename")}
        tabIndex={-1}
        hidden={!renaming}
        className="mt-6 max-w-xl scroll-mt-20 rounded-lg"
      >
        {renaming ? <StudioTeamCard /> : null}
      </div>
    </section>
  );
}
