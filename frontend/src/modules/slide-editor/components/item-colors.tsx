"use client";

import { useTranslations } from "next-intl";
import { colorsOfItem, withItemColors } from "../lib/item-colors";
import type { ItemColorsProps } from "../types-look";
import { ColorField } from "./color-field";

/** The icon and the box of one item in colours of their own. */
export function ItemColors({
  view: { slide, editing },
  item,
  offered,
}: Readonly<ItemColorsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.itemColors");
  const own = colorsOfItem(slide.look, item);
  const paint = (change: Partial<typeof own>, control?: string): void =>
    editing.restyle({
      slide: slide.index,
      change: (before) => withItemColors(before, item, change),
      control,
    });
  return (
    <div className="flex flex-col gap-2 pb-3">
      {offered.map((color) => (
        <ColorField
          key={color}
          label={t(color)}
          value={own[color]}
          onChange={(value) =>
            paint({ [color]: value }, `color ${item} ${color}`)
          }
          onClear={() => paint({ [color]: null })}
        />
      ))}
    </div>
  );
}
