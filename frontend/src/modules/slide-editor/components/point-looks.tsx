"use client";

import { useTranslations } from "next-intl";
import { Palette } from "lucide-react";
import { ADDED_LIST } from "../constants";
import { POINT_TOOL } from "../look-constants";
import { pointsOf } from "../lib/points";
import type { PointLooksProps, PointPanelProps } from "../types-points";
import { IconImage } from "./icon-image";
import { IconPicker } from "./icon-picker";
import { ItemColors } from "./item-colors";

/** Opens the icons and the colours of one point, where the slide draws them. */
export function PointLooks({
  view: { editing, slide, readOnly },
  point: { list, at, name },
  offered,
  open,
  panel,
  onOpen,
}: Readonly<PointLooksProps>): React.ReactElement {
  const own = slide.lists[list]?.[at];
  const icon = editing.server.icons.find((each) => each.name === own);
  const drawings = {
    icon: icon ? <IconImage drawing={icon.drawing} /> : "+",
    color: <Palette className="size-4" aria-hidden="true" />,
  };
  return (
    <>
      {offered.map((tool) => (
        <button
          key={tool}
          type="button"
          aria-label={name(tool)}
          title={name(tool)}
          aria-expanded={open === tool}
          aria-controls={open === tool ? panel : undefined}
          disabled={readOnly}
          className={POINT_TOOL}
          onClick={() => onOpen(open === tool ? null : tool)}
        >
          {drawings[tool]}
        </button>
      ))}
    </>
  );
}

/** The icons or the colours of one point. */
export function PointPanel({
  view,
  point: { list, at },
  item,
  colors,
  open,
  panel,
  onClose,
}: Readonly<PointPanelProps>): React.ReactElement {
  const t = useTranslations("slideEditor.itemColors");
  const { editing, slide } = view;
  const points = pointsOf(slide, list);
  if (open === "color") {
    return (
      <div id={panel} role="group" aria-label={t("title")}>
        <ItemColors view={view} item={item} offered={colors} />
      </div>
    );
  }
  return (
    <IconPicker
      id={panel}
      icons={editing.server.icons}
      chosen={points[at]?.icon ?? ""}
      canBeNone={list === ADDED_LIST}
      onChoose={(icon) => {
        onClose();
        editing.arrange({
          slide: slide.index,
          list,
          points: points.map((each, other) =>
            other === at ? { ...each, icon } : each,
          ),
        });
      }}
    />
  );
}
