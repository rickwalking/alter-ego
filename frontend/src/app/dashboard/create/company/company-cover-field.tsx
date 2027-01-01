"use client";

import Image from "next/image";
import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { CoverPhotoModal, type CoverPhotoSource } from "@/modules/slide-editor";
import type { KeptPicture } from "@/schemas/slide-picture";
import { CompanyChoice } from "./company-choice";
import {
  COVER_SOURCES,
  DESIGN_COVER,
  type CompanyCover,
} from "./company-cover";

const GROUP = "cover";
const SMALL = { width: 80, height: 100 };

/** The chosen photo with its author, and the way to choose one. */
function ChosenPhoto({
  source,
  photo,
  onKept,
}: Readonly<{
  source: CoverPhotoSource;
  photo: KeptPicture | undefined;
  onKept: (photo: KeptPicture) => void;
}>): React.ReactElement {
  const t = useTranslations("companyCreate.cover");
  const [open, setOpen] = useState(false);
  const stateId = useId();
  const author = photo?.credit?.author;
  return (
    <div className="mt-2 flex items-center gap-4">
      {photo?.small === undefined ? null : (
        <Image
          src={photo.small}
          alt={t("chosen")}
          {...SMALL}
          unoptimized
          className="aspect-[4/5] w-20 shrink-0 rounded-md object-cover"
        />
      )}
      <div className="flex min-w-0 flex-col items-start gap-2 text-sm">
        <NeonButton
          variant="outline"
          className="min-h-11"
          aria-haspopup="dialog"
          aria-describedby={stateId}
          onClick={() => setOpen(true)}
        >
          {t(photo === undefined ? "choose" : "change")}
        </NeonButton>
        <p id={stateId} role="status" className="text-text-muted">
          {photo === undefined ? t("missing") : null}
          {photo !== undefined && author === undefined ? t("ready") : null}
          {author === undefined ? null : t("readyWithAuthor", { author })}
        </p>
      </div>
      <CoverPhotoModal
        source={source}
        title={t(`sources.${source}.title`)}
        rights={t("rights")}
        open={open}
        onClose={() => setOpen(false)}
        onKept={onKept}
      />
    </div>
  );
}

/** The cover the design makes, or a photo: one to send, or one to find. */
export function CompanyCoverField({
  value,
  onChange,
}: Readonly<{
  value: CompanyCover;
  onChange: (cover: CompanyCover) => void;
}>): React.ReactElement {
  const t = useTranslations("companyCreate.cover");
  const { source, photos } = value;
  return (
    <fieldset>
      <legend className="text-sm font-semibold">{t("label")}</legend>
      <p className="mt-1 text-sm text-text-muted">{t("hint")}</p>
      <div className="-mx-3 mt-2 flex flex-col gap-1">
        {COVER_SOURCES.map((each) => (
          <CompanyChoice
            key={each}
            group={GROUP}
            value={each}
            name={t(`sources.${each}.name`)}
            description={t(`sources.${each}.description`)}
            checked={source === each}
            onChoose={() => onChange({ source: each, photos })}
          />
        ))}
      </div>
      {source === DESIGN_COVER ? null : (
        <ChosenPhoto
          key={source}
          source={source}
          photo={photos[source]}
          onKept={(photo) =>
            onChange({ source, photos: { ...photos, [source]: photo } })
          }
        />
      )}
    </fieldset>
  );
}
