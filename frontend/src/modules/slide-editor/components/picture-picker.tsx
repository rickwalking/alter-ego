"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonModal } from "@/components/molecules/neon-modal";
import { takesPictures } from "../lib/pictures";
import { NEW_PLACE } from "../look-constants";
import type { PicturePickerProps } from "../types-picture";
import { PictureDialog } from "./picture-dialog";

/** Another picture for this slide, or its own one again. */
export function PicturePicker({
  view,
  backdrop,
  inPlaceOfDrawing = false,
  onChange,
}: Readonly<PicturePickerProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictureChoice");
  const [open, setOpen] = useState(false);
  const close = (): void => setOpen(false);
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
      <NeonModal
        open={open}
        size="wide"
        onClose={close}
        title={t("title", { number: view.slide.index })}
        closeLabel={t("close")}
        footer={
          <div className="mt-4 flex justify-end">
            <NeonButton variant="ghost" onClick={close}>
              {t("close")}
            </NeonButton>
          </div>
        }
      >
        <PictureDialog
          projectId={view.projectId}
          chosen={backdrop.picture}
          onKept={(kept) => {
            close();
            onChange({ ...NEW_PLACE, ...kept });
          }}
        />
      </NeonModal>
    </div>
  );
}
