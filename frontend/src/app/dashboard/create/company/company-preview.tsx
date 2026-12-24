"use client";

import { useState } from "react";
import Image from "next/image";
import { useTranslations } from "next-intl";

/**
 * The reference deck of each profile, by its folder in `public/business-profiles/`.
 * The test company has the rules and the template of the insurance one.
 */
const REFERENCE_DECKS: Readonly<Record<string, string>> = {
  "seguros-de-vida": "seguros-de-vida",
  "seguros-teste": "seguros-de-vida",
};
const REFERENCE_SLIDES = [1, 2, 3, 4, 5, 6, 7, 8] as const;
const SLIDE_WIDTH = 800;
const SLIDE_HEIGHT = 1000;

function slideSrc(deck: string, slide: number): string {
  return `/business-profiles/${deck}/slide_${slide}.webp`;
}

/** The profile's reference deck: what its carousels look like. */
export function CompanyPreview({
  profileKey,
}: Readonly<{ profileKey: string }>): React.ReactElement | null {
  const t = useTranslations("companyCreate.preview");
  const [current, setCurrent] = useState<number>(1);
  const deck = REFERENCE_DECKS[profileKey];
  if (!deck) {
    return null;
  }
  return (
    <section aria-label={t("title")} className="w-full max-w-[400px]">
      <Image
        src={slideSrc(deck, current)}
        alt={t("slideAlt", {
          number: current,
          text: t(`slides.${deck}.${current}`),
        })}
        width={SLIDE_WIDTH}
        height={SLIDE_HEIGHT}
        loading="eager"
        className="block h-auto w-full"
      />
      <p className="mt-3 flex justify-between gap-4 text-sm text-text-muted">
        <span>{t("title")}</span>
        <span role="status">
          {t("position", { number: current, total: REFERENCE_SLIDES.length })}
        </span>
      </p>
      <div className="mt-3 grid grid-cols-8 gap-1.5">
        {REFERENCE_SLIDES.map((slide) => (
          <button
            key={slide}
            type="button"
            aria-label={t("show", { number: slide })}
            aria-current={slide === current}
            onClick={() => setCurrent(slide)}
            className="cursor-pointer opacity-60 hover:opacity-100 aria-[current=true]:opacity-100 aria-[current=true]:outline-2 aria-[current=true]:outline-text-primary"
          >
            <Image
              src={slideSrc(deck, slide)}
              alt=""
              width={SLIDE_WIDTH}
              height={SLIDE_HEIGHT}
              className="block h-auto w-full"
            />
          </button>
        ))}
      </div>
    </section>
  );
}
