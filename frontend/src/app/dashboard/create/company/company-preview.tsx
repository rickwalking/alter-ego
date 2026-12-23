"use client";

import { useState } from "react";
import Image from "next/image";
import { useTranslations } from "next-intl";

/** Slides of each profile's reference deck, in `public/business-profiles/`. */
const REFERENCE_SLIDES: Readonly<Record<string, readonly number[]>> = {
  "seguros-de-vida": [1, 2, 3, 4, 5, 6, 7, 8],
};
const SLIDE_WIDTH = 800;
const SLIDE_HEIGHT = 1000;

function slideSrc(profileKey: string, slide: number): string {
  return `/business-profiles/${profileKey}/slide_${slide}.webp`;
}

/** The profile's reference deck: what its carousels look like. */
export function CompanyPreview({
  profileKey,
}: Readonly<{ profileKey: string }>): React.ReactElement | null {
  const t = useTranslations("companyCreate.preview");
  const [current, setCurrent] = useState(1);
  const slides = REFERENCE_SLIDES[profileKey];
  if (!slides) {
    return null;
  }
  return (
    <section aria-label={t("title")} className="w-full max-w-[400px]">
      <Image
        src={slideSrc(profileKey, current)}
        alt={t("slideAlt", {
          number: current,
          text: t(`slides.${profileKey}.${current}`),
        })}
        width={SLIDE_WIDTH}
        height={SLIDE_HEIGHT}
        loading="eager"
        className="block h-auto w-full"
      />
      <p className="mt-3 flex justify-between gap-4 text-sm text-text-muted">
        <span>{t("title")}</span>
        <span role="status">
          {t("position", { number: current, total: slides.length })}
        </span>
      </p>
      <div className="mt-3 grid grid-cols-8 gap-1.5">
        {slides.map((slide) => (
          <button
            key={slide}
            type="button"
            aria-label={t("show", { number: slide })}
            aria-current={slide === current}
            onClick={() => setCurrent(slide)}
            className="cursor-pointer opacity-60 hover:opacity-100 aria-[current=true]:opacity-100 aria-[current=true]:outline-2 aria-[current=true]:outline-text-primary"
          >
            <Image
              src={slideSrc(profileKey, slide)}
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
