"use client";

import { useTranslations } from "next-intl";
import type { SlideExampleProps } from "../types";

/** A cover with the person's name and colors, before there is a real one. */
export function SlideExample({
  answers,
}: Readonly<SlideExampleProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.setup.example");
  const { name, about, colors } = answers;
  return (
    <figure className="w-full max-w-[330px]">
      <div
        className="flex aspect-[4/5] flex-col justify-between rounded-sm p-7"
        style={{ background: colors.accent, color: colors.main }}
      >
        <span
          aria-hidden="true"
          className="block h-2.5 w-14"
          style={{ background: colors.main }}
        />
        <p className="line-clamp-5 text-[1.9rem] leading-[1.08] font-bold tracking-tight break-words">
          {about.trim() || t("title")}
        </p>
        <p className="flex justify-between gap-4 text-xs font-semibold">
          <span className="truncate">{name.trim() || t("name")}</span>
          <span className="shrink-0">{t("position")}</span>
        </p>
      </div>
      <figcaption className="mt-3 text-sm text-text-muted">
        {t("caption")}
      </figcaption>
    </figure>
  );
}
