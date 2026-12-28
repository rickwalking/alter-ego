"use client";

import { useTranslations } from "next-intl";
import { ADDED_LIST, MOST_ADDED, NEW_POINT_ICON } from "../constants";
import { useFocusOnNew } from "../hooks/use-focus-on-new";
import { freePlace, livePage } from "../lib/free-place";
import { moveOf, partOf } from "../lib/moves";
import { pointPath, pointsOf } from "../lib/points";
import type { AddedTextsProps } from "../types-points";
import { AddButton } from "./add-button";
import { PointTools } from "./point-tools";

/** The texts a person put on the slide, with or without an icon, and one more. */
export function AddedTexts({
  view,
  row,
}: Readonly<AddedTextsProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.added");
  const { editing, slide, readOnly } = view;
  const points = pointsOf(slide, ADDED_LIST);
  const { place, focusNext } = useFocusOnNew(points.length);
  const paths = points.map((_point, at) => pointPath(ADDED_LIST, at));
  const fixed = readOnly || editing.server.texts_final;
  const isFull = points.length >= MOST_ADDED;
  const add = (icon: string): void => {
    const taken = paths.map((path) => moveOf(slide.look, partOf(path)));
    editing.arrange({
      slide: slide.index,
      list: ADDED_LIST,
      points: [...points, { from: null, icon }],
      move: freePlace(livePage(), taken),
    });
    focusNext();
    view.select(pointPath(ADDED_LIST, points.length));
  };
  if (fixed && points.length === 0) {
    return null;
  }
  return (
    <div ref={place} className="mt-6 flex flex-col gap-4">
      <h3 className="text-base font-semibold">{t("title")}</h3>
      {paths.map((path, at) => (
        <section key={path} aria-label={t("point", { number: at + 1 })}>
          <PointTools view={view} list={ADDED_LIST} at={at} hasIcons />
          <ul>{row(path, t("text"))}</ul>
        </section>
      ))}
      {fixed ? null : (
        <div className="flex flex-col gap-2">
          <AddButton disabled={isFull} onAdd={() => add("")}>
            {t("add")}
          </AddButton>
          <AddButton disabled={isFull} onAdd={() => add(NEW_POINT_ICON)}>
            {t("addWithIcon")}
          </AddButton>
          <p className="text-sm text-text-muted">
            {isFull ? t("full", { most: MOST_ADDED }) : t("hint")}
          </p>
        </div>
      )}
    </div>
  );
}
