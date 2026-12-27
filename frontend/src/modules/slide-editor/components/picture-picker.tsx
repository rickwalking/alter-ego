"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonModal } from "@/components/molecules/neon-modal";
import { hasPicturePlace } from "../lib/live-look";
import { areReady } from "../lib/pictures";
import { NEW_PLACE } from "../look-constants";
import type { PicturePickerProps } from "../types-picture";
import { PictureDialog } from "./picture-dialog";

/** Another picture for this slide, or its own one again. */
export function PicturePicker({
  view,
  backdrop,
  onChange,
}: Readonly<PicturePickerProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictureChoice");
  const [open, setOpen] = useState(false);
  const close = (): void => setOpen(false);
  const body = view.drawing?.bodies[view.slides.indexOf(view.slide)] ?? "";
  if (!areReady(view.pictures) || !hasPicturePlace(body)) {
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
        {t("open")}
      </NeonButton>
      {backdrop.picture === null ? null : (
        <NeonButton
          variant="ghost"
          className="h-11 lg:h-9"
          onClick={() => onChange({ ...NEW_PLACE, picture: null })}
        >
          {t("own")}
        </NeonButton>
      )}
      <NeonModal
        open={open}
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
          onKept={(picture) => {
            close();
            onChange({ ...NEW_PLACE, picture });
          }}
        />
      </NeonModal>
    </div>
  );
}
