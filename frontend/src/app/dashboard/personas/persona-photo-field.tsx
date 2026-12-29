"use client";

import Image from "next/image";
import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { squarePhoto } from "./persona-photo";

const PHOTO_TYPES = "image/jpeg,image/png,image/webp";

interface PersonaPhotoFieldProps {
  photo: string | null;
  onChange: (photo: string | null) => void;
}

/** The photo the persona signs with, made square before it is sent. */
export function PersonaPhotoField({
  photo,
  onChange,
}: Readonly<PersonaPhotoFieldProps>): React.ReactElement {
  const t = useTranslations("personas.form");
  const hintId = useId();
  const [unread, setUnread] = useState(false);
  const read = async (file: File): Promise<void> => {
    try {
      onChange(await squarePhoto(file));
      setUnread(false);
    } catch {
      setUnread(true);
    }
  };
  return (
    <div className="flex flex-wrap items-center gap-3">
      {photo ? (
        <Image
          unoptimized
          width={64}
          height={64}
          src={photo}
          alt={t("identity.photoAlt")}
          className="size-16 rounded-full object-cover"
        />
      ) : null}
      <label className="relative inline-flex min-h-11 cursor-pointer items-center rounded-md border border-neon-cyan px-4 text-sm font-semibold text-neon-cyan focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-neon-cyan hover:bg-neon-cyan-dim">
        {t("identity.choosePhoto")}
        <input
          type="file"
          accept={PHOTO_TYPES}
          aria-describedby={hintId}
          className="sr-only"
          onChange={({ target }) => {
            const file = target.files?.[0];
            target.value = "";
            if (file) {
              void read(file);
            }
          }}
        />
      </label>
      {photo ? (
        <NeonButton variant="ghost" onClick={() => onChange(null)}>
          {t("identity.removePhoto")}
        </NeonButton>
      ) : null}
      <p id={hintId} className="w-full text-[11px] text-text-dim">
        {t("identity.photoHint")}
      </p>
      {unread ? (
        <p role="alert" className="w-full text-xs text-neon-red">
          {t("errors.photo")}
        </p>
      ) : null}
    </div>
  );
}
