"use client";

import { useId, useMemo, useState } from "react";
import { useTranslations } from "next-intl";
import { ArrowDown, ArrowUp, Trash2 } from "lucide-react";
import { ADDED_LIST } from "../constants";
import { POINT_TOOL } from "../look-constants";
import { itemColors } from "../lib/item-colors";
import { partOf } from "../lib/moves";
import { movedPoint, pointPath, pointsOf } from "../lib/points";
import type {
  PointLook,
  PointOrderProps,
  PointToolsProps,
} from "../types-points";
import { PointLooks, PointPanel } from "./point-looks";

/** One place up or down in the list. */
function PointOrder({
  number,
  count,
  fixed,
  onMove,
}: Readonly<PointOrderProps>): React.ReactElement {
  const t = useTranslations("slideEditor.points");
  return (
    <>
      <button
        type="button"
        aria-label={t("up", { number })}
        title={t("up", { number })}
        disabled={fixed || number === 1}
        className={POINT_TOOL}
        onClick={() => onMove(-1)}
      >
        <ArrowUp className="size-4" aria-hidden="true" />
      </button>
      <button
        type="button"
        aria-label={t("down", { number })}
        title={t("down", { number })}
        disabled={fixed || number === count}
        className={POINT_TOOL}
        onClick={() => onMove(1)}
      >
        <ArrowDown className="size-4" aria-hidden="true" />
      </button>
    </>
  );
}

/** What can be done with one point: another icon, colour or place, or away with it. */
export function PointTools({
  view,
  list,
  at,
  hasIcons,
}: Readonly<PointToolsProps>): React.ReactElement {
  const isOwn = list === ADDED_LIST;
  const t = useTranslations(isOwn ? "slideEditor.added" : "slideEditor.points");
  const panel = useId();
  const [open, setOpen] = useState<PointLook | null>(null);
  const { editing, slide, slides, drawing, readOnly } = view;
  const item = partOf(pointPath(list, at));
  const body = drawing?.bodies[slides.indexOf(slide)] ?? "";
  const colors = useMemo(() => itemColors(body, item), [body, item]);
  const points = pointsOf(slide, list);
  const number = at + 1;
  const point = { list, at, name: (tool: PointLook) => t(tool, { number }) };
  const offered: PointLook[] = [
    ...(hasIcons ? (["icon"] as const) : []),
    ...(colors.length > 0 ? (["color"] as const) : []),
  ];
  const fixed = readOnly || editing.server.texts_final;
  const arrange = (next: typeof points): void => {
    view.select(null);
    editing.arrange({ slide: slide.index, list, points: next });
  };
  return (
    <>
      <div className="flex items-center justify-end gap-1">
        <h3 className="mr-auto text-sm font-medium">
          {t("point", { number })}
        </h3>
        <PointLooks
          view={view}
          point={point}
          offered={offered}
          open={open}
          panel={panel}
          onOpen={setOpen}
        />
        {isOwn ? null : (
          <PointOrder
            number={number}
            count={points.length}
            fixed={fixed}
            onMove={(step) => arrange(movedPoint(points, at, step))}
          />
        )}
        <button
          type="button"
          aria-label={t("remove", { number })}
          title={t("remove", { number })}
          disabled={fixed}
          className={POINT_TOOL}
          onClick={() => arrange(points.filter((_each, other) => other !== at))}
        >
          <Trash2 className="size-4" aria-hidden="true" />
        </button>
      </div>
      {open && !readOnly ? (
        <PointPanel
          view={view}
          point={point}
          item={item}
          colors={colors}
          open={open}
          panel={panel}
          onClose={() => setOpen(null)}
        />
      ) : null}
    </>
  );
}
