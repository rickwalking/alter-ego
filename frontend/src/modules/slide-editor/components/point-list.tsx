"use client";

import { useMemo } from "react";
import { useTranslations } from "next-intl";
import { MOST_POINTS } from "../constants";
import { useFocusOnNew } from "../hooks/use-focus-on-new";
import { drawsIcons, drawsLabels } from "../lib/drawing";
import {
  hasLabels,
  oneMore,
  POINT_TEXTS,
  pointPath,
  pointsOf,
  unwrittenPoint,
} from "../lib/points";
import type { PointListProps } from "../types-points";
import { AddButton } from "./add-button";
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
  const { place, focusNext } = useFocusOnNew(points.length);
  const fixed = readOnly || editing.server.texts_final;
  const unwritten = unwrittenPoint(slide, list, view.language);
  const add = (): void => {
    if (unwritten !== null) {
      view.select(pointPath(list, unwritten));
      return;
    }
    editing.arrange({ slide: slide.index, list, points: oneMore(points) });
    focusNext();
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
          <AddButton
            disabled={points.length >= MOST_POINTS && unwritten === null}
            onAdd={add}
          >
            {t("add")}
          </AddButton>
          <p className="mt-1 text-xs text-text-muted">{t("bothLanguages")}</p>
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
