"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { hasNothingUnder, takesPictures } from "../lib/pictures";
import { NEW_PLACE } from "../look-constants";
import type { PicturePickerProps } from "../types-picture";
import { PictureModal } from "./picture-modal";

/** Takes the chosen picture off, and says what the slide then shows. */
function TakeOff({
  view,
  inPlaceOfDrawing,
  onTakeOff,
}: Readonly<
  Pick<PicturePickerProps, "view" | "inPlaceOfDrawing"> & {
    onTakeOff: () => void;
  }
>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const hintId = useId();
  const nothingUnder = !inPlaceOfDrawing && hasNothingUnder(view);
  const ownKey = nothingUnder ? "takeOff" : "own";
  return (
    <>
      <NeonButton
        variant="ghost"
        className="h-11 lg:h-9"
        aria-describedby={nothingUnder ? hintId : undefined}
        onClick={onTakeOff}
      >
        {t(inPlaceOfDrawing ? "drawing" : ownKey)}
      </NeonButton>
      {nothingUnder ? (
        <p id={hintId} className="text-xs text-text-muted">
          {t("takeOffHint")}
        </p>
      ) : null}
    </>
  );
}

/** Another picture for this slide, or its own one again when there is one. */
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
        <TakeOff
          view={view}
          inPlaceOfDrawing={inPlaceOfDrawing}
          onTakeOff={() => onChange({ ...NEW_PLACE, picture: null })}
        />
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
