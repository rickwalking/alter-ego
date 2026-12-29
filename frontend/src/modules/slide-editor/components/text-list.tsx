"use client";

import { useMemo } from "react";
import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";
import { ADDED_LIST, CLOSING_LINE, SOURCE_LINE, STAGE } from "../constants";
import { useTextName } from "../hooks/use-text-name";
import { drawnPaths } from "../lib/drawing";
import { toTyped } from "../lib/inline-text";
import { listOf } from "../lib/points";
import type { SlideWork } from "@/schemas/slide-editor";
import type { EditorView, SidePanelProps, TextRowProps } from "../types";
import type { DrawnText } from "../types-points";
import { AddedTexts } from "./added-texts";
import { PointList } from "./point-list";
import { SignatureControls } from "./signature-controls";
import { TextPanel } from "./text-panel";

function TextRow({
  view,
  path,
  name,
  shown,
  pixels,
}: Readonly<TextRowProps>): React.ReactElement {
  const t = useTranslations("slideEditor.text");
  const open = view.selected === path;
  const text = toTyped(view.slide.texts[view.language]?.[path] ?? "");
  return (
    <li
      className={cn(
        "rounded-md border",
        open ? "border-neon-cyan" : "border-[var(--color-neon-card-border)]",
      )}
    >
      <button
        type="button"
        aria-expanded={open}
        className="block min-h-11 w-full rounded-md px-3 py-2 text-left hover:bg-neon-cyan-dim"
        onClick={() => view.select(open ? null : path)}
      >
        <span className="block text-xs text-text-muted">
          {shown ? name : t("notShown", { name })}
        </span>
        {open ? null : (
          <span className="block truncate text-sm">{text || t("empty")}</span>
        )}
      </button>
      {open ? <TextPanel view={view} path={path} pixels={pixels} /> : null}
    </li>
  );
}

/** The texts every slide that has them draws, whatever its template. */
const ALWAYS_DRAWN: ReadonlySet<string> = new Set([CLOSING_LINE, SOURCE_LINE]);

/** Whether the slide has the text, or a place for one that is still empty. */
function isShown(
  slide: SlideWork,
  language: string,
  { path, drawn }: DrawnText,
): boolean {
  const list = listOf(slide, path);
  if (list === ADDED_LIST || ALWAYS_DRAWN.has(path)) {
    return true;
  }
  const isEmpty = !slide.texts[language]?.[path];
  const hasPlace = [...drawn].some((each) => each.startsWith(`${list ?? ""}[`));
  return drawn.has(path) || (isEmpty && hasPlace);
}

function hintOf(view: EditorView): string {
  const { readOnly, textsLocked, slide, editing } = view;
  if (readOnly) {
    return "hintLocked";
  }
  if (textsLocked) {
    return "hintPublished";
  }
  const reviewed = editing.server.stage !== STAGE.FINISHED && slide.approved;
  return reviewed ? "hintApproved" : "hint";
}

/** Every text of the slide, to be changed without the drawing. */
export function TextList({
  view,
  pixels,
}: Readonly<SidePanelProps>): React.ReactElement {
  const t = useTranslations("slideEditor.text");
  const nameOf = useTextName();
  const { slide, language, drawing, slides } = view;
  const position = slides.indexOf(slide);
  const body = drawing?.bodies[position];
  const drawn = useMemo(() => (body ? drawnPaths(body) : null), [body]);
  const row = (
    path: string,
    name: string,
  ): React.ReactElement<TextRowProps> => (
    <TextRow
      key={path}
      view={view}
      path={path}
      name={name}
      shown={!drawn || isShown(slide, language, { path, drawn })}
      pixels={pixels}
    />
  );
  const outside = Object.keys(slide.texts[language] ?? {}).filter(
    (path) => !listOf(slide, path),
  );
  const templateLists = Object.keys(slide.lists).filter(
    (list) => list !== ADDED_LIST,
  );
  return (
    <section aria-labelledby="slide-editor-texts">
      <h2 id="slide-editor-texts" className="text-base font-semibold">
        {t("title")}
      </h2>
      <p className="mt-1 text-sm text-text-muted">{t(hintOf(view))}</p>
      <ul className="mt-3 flex flex-col gap-2">
        {outside.map((path) => row(path, nameOf(path)))}
      </ul>
      {templateLists.map((list) => (
        <PointList
          key={[slide.index, list].join(" ")}
          view={view}
          list={list}
          row={row}
          pixels={pixels}
        />
      ))}
      <AddedTexts key={slide.index} view={view} row={row} />
      <SignatureControls view={view} />
    </section>
  );
}
