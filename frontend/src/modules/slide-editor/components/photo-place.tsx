"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { Backdrop } from "@/schemas/slide-look";
import { canGoBackToDrawing, takesPictures } from "../lib/pictures";
import { NEW_BACKDROP, NEW_PLACE } from "../look-constants";
import type { BackdropControlsProps } from "../types-look";
import type { PicturePickerProps } from "../types-picture";
import { AskPicture } from "./ask-picture";
import { LookSection } from "./look-section";
import { PictureControls } from "./picture-controls";
import { PicturePicker } from "./picture-picker";

const DRAWING: Partial<Backdrop> = {
  ...NEW_PLACE,
  source: "flat",
  picture: null,
};

/** A photo over the drawing; without one there is nothing to place or filter. */
function PhotoControls(
  props: Readonly<PicturePickerProps>,
): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  return (
    <>
      <PicturePicker {...props} inPlaceOfDrawing />
      {props.backdrop.picture === null ? (
        <p className="text-sm text-text-muted">{t("photoHint")}</p>
      ) : (
        <PictureControls {...props} />
      )}
    </>
  );
}

/** The generated picture of the slide, another one, or the drawing it replaced. */
function GeneratedControls(
  props: Readonly<PicturePickerProps>,
): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  const { view, backdrop, onChange } = props;
  if (backdrop.source !== "picture") {
    return (
      <>
        <p className="text-sm text-text-muted">{t("drawingHint")}</p>
        <NeonButton
          variant="outline"
          className="h-11 lg:h-9"
          onClick={() => onChange(NEW_PLACE)}
        >
          {t("generated")}
        </NeonButton>
      </>
    );
  }
  return (
    <>
      <PicturePicker {...props} />
      <NeonButton
        variant="ghost"
        className="h-11 lg:h-9"
        onClick={() => onChange(DRAWING)}
      >
        {t("drawing")}
      </NeonButton>
      <AskPicture key={view.slide.index} {...props} />
      <PictureControls {...props} />
    </>
  );
}

/** What lies in the place of the drawing, where a template draws its own objects. */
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
  const generated = canGoBackToDrawing(view);
  const Controls = generated ? GeneratedControls : PhotoControls;
  return (
    <LookSection title={t(generated ? "pictureTitle" : "photoTitle")}>
      <Controls view={view} backdrop={backdrop} onChange={change} />
    </LookSection>
  );
}
