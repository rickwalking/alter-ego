"use client";

import { useTranslations } from "next-intl";
import type { Backdrop } from "@/schemas/slide-look";
import { BACKDROP_SOURCES, NEW_BACKDROP, RANGES } from "../look-constants";
import type {
  BackdropControlsProps,
  PictureControlsProps,
} from "../types-look";
import { hasNoOwnPicture } from "../lib/pictures";
import { AskPicture } from "./ask-picture";
import { Choice } from "./choice";
import { ColorField } from "./color-field";
import { LookSection } from "./look-section";
import { LookSlider } from "./look-slider";
import { PictureControls } from "./picture-controls";
import { PicturePicker } from "./picture-picker";

/** One colour, or two and the way from one to the other. */
function ColorControls({
  backdrop,
  onChange,
}: Readonly<PictureControlsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  const isGradient = backdrop.source === "gradient";
  return (
    <>
      <ColorField
        label={t(isGradient ? "firstColor" : "color")}
        value={backdrop.color}
        onChange={(color) => onChange({ color }, "color")}
      />
      {isGradient ? (
        <>
          <ColorField
            label={t("lastColor")}
            value={backdrop.color_to}
            onChange={(color) => onChange({ color_to: color }, "color_to")}
          />
          <LookSlider
            label={t("angle")}
            value={backdrop.angle}
            range={RANGES.angle}
            onChange={(angle) => onChange({ angle }, "angle")}
          />
        </>
      ) : null}
    </>
  );
}

/** What is behind the texts of the slide. */
export function BackdropControls({
  view,
  look,
  onChange,
}: Readonly<BackdropControlsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  const backdrop = look.backdrop ?? NEW_BACKDROP;
  const change = (part: Partial<Backdrop>, control?: string): void =>
    onChange(
      { backdrop: { ...backdrop, ...part } },
      control && `backdrop ${control}`,
    );
  const onlyPhotos = hasNoOwnPicture(view);
  const Controls =
    backdrop.source === "picture" ? PictureControls : ColorControls;
  return (
    <LookSection title={t("background")}>
      <Choice
        label={t("source")}
        hideLabel
        value={backdrop.source}
        options={BACKDROP_SOURCES.map((value) => ({
          value,
          label: t(`sources.${value}`),
        }))}
        onChoose={(source) => change({ source })}
      />
      {backdrop.source === "picture" ? (
        <>
          <PicturePicker
            view={view}
            backdrop={backdrop}
            inPlaceOfDrawing={onlyPhotos}
            onChange={change}
          />
          {onlyPhotos ? null : (
            <AskPicture
              key={view.slide.index}
              view={view}
              backdrop={backdrop}
              onChange={change}
            />
          )}
        </>
      ) : null}
      <Controls backdrop={backdrop} onChange={change} />
    </LookSection>
  );
}
