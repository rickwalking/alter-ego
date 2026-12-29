"use client";

import { useTranslations } from "next-intl";
import type { Backdrop } from "@/schemas/slide-look";
import { takesPictures } from "../lib/pictures";
import { NEW_BACKDROP } from "../look-constants";
import type { BackdropControlsProps } from "../types-look";
import { LookSection } from "./look-section";
import { PictureControls } from "./picture-controls";
import { PicturePicker } from "./picture-picker";

/** A photo in the place of the drawing, where a template draws its own objects. */
export function PhotoPlace({
  view,
  look,
  onChange,
}: Readonly<BackdropControlsProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.pictureChoice");
  const backdrop = look.backdrop ?? NEW_BACKDROP;
  const change = (part: Partial<Backdrop>, control?: string): void =>
    onChange(
      { backdrop: { ...backdrop, ...part } },
      control && `backdrop ${control}`,
    );
  if (!takesPictures(view)) {
    return null;
  }
  return (
    <LookSection title={t("photoTitle")}>
      <PicturePicker
        view={view}
        backdrop={backdrop}
        inPlaceOfDrawing
        onChange={change}
      />
      {backdrop.picture === null ? (
        <p className="text-sm text-text-muted">{t("photoHint")}</p>
      ) : (
        <PictureControls backdrop={backdrop} onChange={change} />
      )}
    </LookSection>
  );
}
