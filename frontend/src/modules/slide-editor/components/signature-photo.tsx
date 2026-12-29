"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NO_PHOTO } from "../lib/signature";
import type { SignaturePhotoProps } from "../types-signature";
import { PictureModal } from "./picture-modal";

function stateOf(photo: string | null, hasOwn: boolean): string {
  if (photo === null) {
    return hasOwn ? "photoOwn" : "photoMissing";
  }
  return photo === NO_PHOTO ? "photoNone" : "photoChosen";
}

/** The photo beside the name on the last slide: the author's, another, or none. */
export function SignaturePhoto({
  view,
  photo,
  onChange,
}: Readonly<SignaturePhotoProps>): React.ReactElement {
  const t = useTranslations("slideEditor.signature");
  const [open, setOpen] = useState(false);
  const { signature } = view.editing.server;
  const shown = photo === null ? signature.photo : photo !== NO_PHOTO;
  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm">{t(stateOf(photo, signature.photo))}</p>
      <div className="flex flex-wrap gap-2">
        <NeonButton
          variant="outline"
          className="h-11 lg:h-9"
          aria-haspopup="dialog"
          onClick={() => setOpen(true)}
        >
          {t("choosePhoto")}
        </NeonButton>
        {shown ? (
          <NeonButton
            variant="ghost"
            className="h-11 lg:h-9"
            onClick={() => onChange(NO_PHOTO)}
          >
            {t("noPhoto")}
          </NeonButton>
        ) : null}
      </div>
      <PictureModal
        projectId={view.projectId}
        title={t("photoTitle")}
        hint={t("photoHint")}
        chosen={photo}
        ownPicturesOnly
        open={open}
        onClose={() => setOpen(false)}
        onKept={({ picture }) => onChange(picture)}
      />
    </div>
  );
}
