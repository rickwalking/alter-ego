"use client";

import { useTranslations } from "next-intl";
import type { Shade } from "@/schemas/slide-look";
import { RANGES, SHADES } from "../look-constants";
import { SHADE_NAMES, shadeOf } from "../lib/look-presets";
import type { LookPartProps, ShadeFieldsProps } from "../types-look";
import { Choice } from "./choice";
import { ColorField } from "./color-field";
import { LookSection } from "./look-section";
import { LookSlider } from "./look-slider";

const AMOUNTS = [
  ["strength", RANGES.percent],
  ["angle", RANGES.angle],
  ["start", RANGES.percent],
  ["end", RANGES.percent],
] as const;

function ShadeFields({
  shade,
  onChange,
}: Readonly<ShadeFieldsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  return (
    <>
      <ColorField
        label={t("shadeColor")}
        value={shade.color}
        onChange={(color) => onChange({ color }, "color")}
      />
      {AMOUNTS.map(([name, range]) => (
        <LookSlider
          key={name}
          label={t(name)}
          value={shade[name]}
          range={range}
          onChange={(value) => onChange({ [name]: value }, name)}
        />
      ))}
    </>
  );
}

/** The gradient between the background and the texts. */
export function ShadeControls({
  look: { shade },
  onChange,
}: Readonly<LookPartProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  const change = (part: Partial<Shade>, control?: string): void => {
    if (shade) {
      onChange({ shade: { ...shade, ...part } }, control && `shade ${control}`);
    }
  };
  return (
    <LookSection title={t("shade")}>
      <p className="text-sm text-text-muted">{t("shadeHint")}</p>
      <Choice
        label={t("shade")}
        hideLabel
        value={shadeOf(shade)}
        options={SHADE_NAMES.map((value) => ({
          value,
          label: t(`shades.${value}`),
        }))}
        onChoose={(name) => onChange({ shade: SHADES[name] })}
      />
      {shade && shade.strength > 0 ? (
        <ShadeFields shade={shade} onChange={change} />
      ) : null}
    </LookSection>
  );
}
