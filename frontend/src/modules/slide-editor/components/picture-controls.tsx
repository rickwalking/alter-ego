"use client";

import { useTranslations } from "next-intl";
import { PLAIN_FOCUS, RANGES } from "../look-constants";
import { FILTER_NAMES, filterOf, filterValues } from "../lib/look-presets";
import type { PictureControlsProps } from "../types-look";
import { Choice } from "./choice";
import { LookSlider } from "./look-slider";

const LIGHT = ["brightness", "contrast", "saturation"] as const;

/** Filters, place and light of the slide's picture. */
export function PictureControls({
  backdrop,
  onChange,
}: Readonly<PictureControlsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  return (
    <>
      <Choice
        label={t("filter")}
        value={filterOf(backdrop)}
        options={FILTER_NAMES.map((value) => ({
          value,
          label: t(`filters.${value}`),
        }))}
        onChoose={(name) => onChange(filterValues(name))}
      />
      <LookSlider
        label={t("zoom")}
        value={backdrop.zoom}
        range={RANGES.zoom}
        onChange={(zoom) => onChange({ zoom }, "zoom")}
      />
      <LookSlider
        label={t("focusX")}
        value={backdrop.focus_x ?? PLAIN_FOCUS.x}
        range={RANGES.percent}
        onChange={(value) => onChange({ focus_x: value }, "focus_x")}
      />
      <LookSlider
        label={t("focusY")}
        value={backdrop.focus_y ?? PLAIN_FOCUS.y}
        range={RANGES.percent}
        onChange={(value) => onChange({ focus_y: value }, "focus_y")}
      />
      <details>
        <summary className="min-h-11 cursor-pointer py-2 text-sm text-neon-cyan lg:min-h-8">
          {t("fineTune")}
        </summary>
        {LIGHT.map((name) => (
          <LookSlider
            key={name}
            label={t(name)}
            value={backdrop[name]}
            range={RANGES.level}
            onChange={(value) => onChange({ [name]: value }, name)}
          />
        ))}
        <LookSlider
          label={t("blur")}
          value={backdrop.blur}
          range={RANGES.blur}
          onChange={(blur) => onChange({ blur }, "blur")}
        />
      </details>
    </>
  );
}
