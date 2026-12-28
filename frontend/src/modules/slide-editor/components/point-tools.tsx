"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { ArrowDown, ArrowUp, Trash2 } from "lucide-react";
import { movedPoint, pointsOf } from "../lib/points";
import type { PointToolsProps } from "../types-points";
import { IconImage } from "./icon-image";
import { IconPicker } from "./icon-picker";

const TOOL =
  "flex size-11 items-center justify-center rounded-md hover:bg-neon-cyan-dim disabled:cursor-not-allowed disabled:opacity-40 lg:size-9";

/** What can be done with one point: another icon, another place, or away with it. */
export function PointTools({
  view,
  list,
  at,
  hasIcons,
}: Readonly<PointToolsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.points");
  const pickerId = useId();
  const [picking, setPicking] = useState(false);
  const { editing, slide, readOnly } = view;
  const points = pointsOf(slide, list);
  const number = at + 1;
  const fixed = readOnly || editing.server.texts_final;
  const own = points[at]?.icon ?? "";
  const icon = editing.server.icons.find((each) => each.name === own);
  const arrange = (next: typeof points): void => {
    view.select(null);
    editing.arrange({ slide: slide.index, list, points: next });
  };
  const choose = (name: string): void => {
    setPicking(false);
    editing.arrange({
      slide: slide.index,
      list,
      points: points.map((each, other) =>
        other === at ? { ...each, icon: name } : each,
      ),
    });
  };
  return (
    <>
      <div className="flex items-center justify-end gap-1">
        <h3 className="mr-auto text-sm font-medium">
          {t("point", { number })}
        </h3>
        {hasIcons ? (
          <button
            type="button"
            aria-label={t("icon", { number })}
            title={t("icon", { number })}
            aria-expanded={picking}
            aria-controls={picking ? pickerId : undefined}
            disabled={readOnly}
            className={TOOL}
            onClick={() => setPicking(!picking)}
          >
            {icon ? <IconImage drawing={icon.drawing} /> : "+"}
          </button>
        ) : null}
        <button
          type="button"
          aria-label={t("up", { number })}
          title={t("up", { number })}
          disabled={fixed || at === 0}
          className={TOOL}
          onClick={() => arrange(movedPoint(points, at, -1))}
        >
          <ArrowUp className="size-4" aria-hidden="true" />
        </button>
        <button
          type="button"
          aria-label={t("down", { number })}
          title={t("down", { number })}
          disabled={fixed || number === points.length}
          className={TOOL}
          onClick={() => arrange(movedPoint(points, at, 1))}
        >
          <ArrowDown className="size-4" aria-hidden="true" />
        </button>
        <button
          type="button"
          aria-label={t("remove", { number })}
          title={t("remove", { number })}
          disabled={fixed}
          className={TOOL}
          onClick={() => arrange(points.filter((_each, other) => other !== at))}
        >
          <Trash2 className="size-4" aria-hidden="true" />
        </button>
      </div>
      {picking ? (
        <IconPicker
          id={pickerId}
          icons={editing.server.icons}
          chosen={own}
          onChoose={choose}
        />
      ) : null}
    </>
  );
}
