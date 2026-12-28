"use client";

import { useEffect, useMemo, useRef } from "react";
import { useTranslations } from "next-intl";
import { Plus } from "lucide-react";
import { MOST_POINTS, NEW_POINT_ICON } from "../constants";
import { drawsIcons, drawsLabels } from "../lib/drawing";
import { hasLabels, POINT_TEXTS, pointPath, pointsOf } from "../lib/points";
import type { PointListProps } from "../types-points";
import { PointLabel } from "./point-label";
import { PointTools } from "./point-tools";

/** The points of one list: their texts, and what can be done with each. */
export function PointList({
  view,
  list,
  row,
}: Readonly<PointListProps>): React.ReactElement {
  const t = useTranslations("slideEditor.points");
  const { editing, slide, slides, drawing, readOnly } = view;
  const body = drawing?.bodies[slides.indexOf(slide)];
  const hasIcons = useMemo(() => Boolean(body && drawsIcons(body)), [body]);
  const isLabelled = useMemo(
    () => Boolean(body && drawsLabels(body)) && hasLabels(slide, list),
    [body, slide, list],
  );
  const points = pointsOf(slide, list);
  const place = useRef<HTMLDivElement>(null);
  const isNew = useRef(false);
  useEffect(() => {
    if (isNew.current) {
      isNew.current = false;
      place.current?.querySelector("textarea")?.focus();
    }
  }, [points.length]);
  const fixed = readOnly || editing.server.texts_final;
  const add = (): void => {
    const last = points.at(-1)?.icon;
    editing.arrange({
      slide: slide.index,
      list,
      points: [...points, { from: null, icon: last ?? NEW_POINT_ICON }],
    });
    isNew.current = true;
    view.select(pointPath(list, points.length));
  };
  return (
    <div ref={place} className="mt-5 flex flex-col gap-4">
      {points.map((_point, at) => (
        <section
          key={pointPath(list, at)}
          aria-label={t("point", { number: at + 1 })}
        >
          <PointTools view={view} list={list} at={at} hasIcons={hasIcons} />
          <ul className="flex flex-col gap-2">
            {POINT_TEXTS.map((text) => row(pointPath(list, at, text), t(text)))}
          </ul>
          {isLabelled ? (
            <PointLabel view={view} path={pointPath(list, at, "label")} />
          ) : null}
        </section>
      ))}
      {fixed ? null : (
        <div>
          <button
            type="button"
            disabled={points.length >= MOST_POINTS}
            className="flex min-h-11 w-full items-center justify-center gap-2 rounded-md border border-dashed border-[var(--color-neon-card-border)] text-sm hover:bg-neon-cyan-dim disabled:cursor-not-allowed disabled:opacity-50"
            onClick={add}
          >
            <Plus className="size-4" aria-hidden="true" />
            {t("add")}
          </button>
          {points.length >= MOST_POINTS ? (
            <p className="mt-1 text-xs text-text-muted">
              {t("full", { most: MOST_POINTS })}
            </p>
          ) : null}
        </div>
      )}
    </div>
  );
}
