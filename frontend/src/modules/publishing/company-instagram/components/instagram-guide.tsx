"use client";

import { useTranslations } from "next-intl";
import { NeonLink } from "@/components/atoms/neon-link";

const META_DEVELOPERS = "https://developers.facebook.com/";
const META_GUIDE =
  "https://developers.facebook.com/docs/instagram-platform/create-an-instagram-app";
const STEPS = ["account", "app", "product", "people", "token"] as const;

/** Where the token comes from, step by step, in the words of Meta's own pages. */
export function InstagramGuide(): React.ReactElement {
  const t = useTranslations("companyInstagram.guide");
  return (
    <section aria-labelledby="instagram-guide" className="flex flex-col gap-4">
      <h2 id="instagram-guide" className="text-lg font-semibold">
        {t("title")}
      </h2>
      <p className="text-sm text-text-muted">{t("intro")}</p>
      <ol className="flex flex-col gap-4">
        {STEPS.map((step, index) => (
          <li key={step} className="grid grid-cols-[1.75rem_1fr] gap-x-3">
            <span
              aria-hidden="true"
              className="text-base font-semibold text-neon-cyan"
            >
              {index + 1}
            </span>
            <div className="flex flex-col gap-1 text-sm">
              <h3 className="text-base font-semibold">{t(`${step}.title`)}</h3>
              <p className="text-text-muted">{t(`${step}.body`)}</p>
            </div>
          </li>
        ))}
      </ol>
      <p className="text-sm text-text-muted">{t("changes")}</p>
      <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
        <NeonLink href={META_DEVELOPERS} target="_blank" rel="noreferrer">
          {t("open")}
        </NeonLink>
        <NeonLink href={META_GUIDE} target="_blank" rel="noreferrer">
          {t("official")}
        </NeonLink>
      </div>
    </section>
  );
}
