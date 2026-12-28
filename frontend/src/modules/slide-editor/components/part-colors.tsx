"use client";

import { useTranslations } from "next-intl";
import { COLORED_PARTS, NO_COLORS } from "../look-constants";
import type { PartColorsProps } from "../types-look";
import { ColorField } from "./color-field";
import { LookSection } from "./look-section";

/** One colour for all texts of a slide, for its icons and numbers, and for its boxes. */
export function PartColors({
  look,
  hasPicture,
  onChange,
}: Readonly<PartColorsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  const colors = look.colors ?? NO_COLORS;
  const parts = hasPicture ? COLORED_PARTS.picture : COLORED_PARTS.paper;
  return (
    <LookSection title={t("colors")}>
      {parts.map((part) => (
        <ColorField
          key={part}
          label={t(`parts.${part}`)}
          value={colors[part]}
          onChange={(color) =>
            onChange({ colors: { ...colors, [part]: color } }, `color ${part}`)
          }
          onClear={() => onChange({ colors: { ...colors, [part]: null } })}
        />
      ))}
      <p className="text-sm text-text-muted">{t("colorsHint")}</p>
    </LookSection>
  );
}
