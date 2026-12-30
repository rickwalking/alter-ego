"use client";

import { useTranslations } from "next-intl";
import { FEWEST_POINTS } from "../constants";
import { emptyPoint, oneMore, pointPath, pointsOf } from "../lib/points";
import type { MissingPointsProps } from "../types-holds";
import { SlideLink } from "./slide-link";

/** The way to a list with enough points: one more, or the text that is still empty. */
export function MissingPoints({
  view,
  list,
}: Readonly<MissingPointsProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.checks");
  const { editing, slide, readOnly } = view;
  if (readOnly || editing.server.texts_final) {
    return null;
  }
  const empty = emptyPoint(slide, list);
  const points = pointsOf(slide, list);
  const write = (): void => {
    if (empty) {
      view.setLanguage(empty.language);
      view.select(empty.path);
      return;
    }
    editing.arrange({ slide: slide.index, list, points: oneMore(points) });
    view.select(pointPath(list, points.length));
  };
  if (!empty && points.length >= FEWEST_POINTS) {
    return null;
  }
  return <SlideLink onOpen={write}>{t(empty ? "open" : "addPoint")}</SlideLink>;
}
