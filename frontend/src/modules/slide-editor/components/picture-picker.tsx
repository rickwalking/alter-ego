"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { takesPictures } from "../lib/pictures";
import { NEW_PLACE } from "../look-constants";
import type { PicturePickerProps } from "../types-picture";
import { PictureModal } from "./picture-modal";

/** Another picture for this slide, or its own one again. */
export function PicturePicker({
  view,
  backdrop,
  inPlaceOfDrawing = false,
  onChange,
}: Readonly<PicturePickerProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictureChoice");
  const [open, setOpen] = useState(false);
  const photoKey = backdrop.picture === null ? "photo" : "otherPhoto";
  const openKey = inPlaceOfDrawing ? photoKey : "open";
  if (!takesPictures(view)) {
    return null;
  }
  return (
    <div className="flex flex-col gap-2">
      <NeonButton
        variant="outline"
        className="h-11 lg:h-9"
        aria-haspopup="dialog"
        onClick={() => setOpen(true)}
      >
        {t(openKey)}
      </NeonButton>
      {backdrop.picture === null ? null : (
        <NeonButton
          variant="ghost"
          className="h-11 lg:h-9"
          onClick={() => onChange({ ...NEW_PLACE, picture: null })}
        >
          {t(inPlaceOfDrawing ? "drawing" : "own")}
        </NeonButton>
      )}
      <PictureModal
        projectId={view.projectId}
        title={t("title", { number: view.slide.index })}
        chosen={backdrop.picture}
        open={open}
        onClose={() => setOpen(false)}
        onKept={(kept) => onChange({ ...NEW_PLACE, ...kept })}
      />
    </div>
  );
}
