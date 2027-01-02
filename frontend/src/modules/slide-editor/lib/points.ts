import type { SlideWork } from "@/schemas/slide-editor";
import { ADDED_LIST, NEW_POINT_ICON } from "../constants";
import type { Point, TextPlace } from "../types";

type ByLanguage<Value> = Record<string, Record<string, Value>>;

/** The texts of a point, in the order a reader meets them. */
export const POINT_TEXTS = ["title", "body"] as const;

const LABEL = "label" as const;

/** Where one text of a point is. */
export function pointPath(
  list: string,
  at: number,
  text: (typeof POINT_TEXTS)[number] | typeof LABEL = "title",
): string {
  return `${list}[${at}].${text}`;
}

/** The list a text belongs to, if it is a point's. */
export function listOf(slide: SlideWork, path: string): string | undefined {
  return Object.keys(slide.lists).find((list) => path.startsWith(`${list}[`));
}

/** The list a finding is about: it names the list, or a text of one of its points. */
export function listNamed(slide: SlideWork, field: string): string | undefined {
  return field in slide.lists ? field : listOf(slide, field);
}

/** Whether the points of a list have a label of their own beside them. */
export function hasLabels(slide: SlideWork, list: string): boolean {
  return Object.values(slide.texts).some((own) =>
    Object.keys(own).some(
      (path) => path.startsWith(`${list}[`) && path.endsWith(`.${LABEL}`),
    ),
  );
}

/** The points of a list as they are. */
export function pointsOf(slide: SlideWork, list: string): Point[] {
  return (slide.lists[list] ?? []).map((icon, from) => ({ from, icon }));
}

/** The points with an empty one at the end. */
export function oneMore(points: Point[]): Point[] {
  const last = points.at(-1)?.icon;
  return [...points, { from: null, icon: last ?? NEW_POINT_ICON }];
}

/** The first text of a list that nobody wrote yet; null when every one is written. */
export function emptyPoint(
  slide: SlideWork,
  list: string,
): Pick<TextPlace, "language" | "path"> | null {
  const places = Object.keys(slide.texts).flatMap((language) =>
    pointsOf(slide, list).flatMap((_point, at) =>
      POINT_TEXTS.map((text) => ({
        language,
        path: pointPath(list, at, text),
      })),
    ),
  );
  return (
    places.find(
      ({ language, path }) => !slide.texts[language]?.[path]?.trim(),
    ) ?? null
  );
}

/** The first point without any text in a language: the other one may have it. */
export function unwrittenPoint(
  slide: SlideWork,
  list: string,
  language: string,
): number | null {
  const own = slide.texts[language] ?? {};
  const at = pointsOf(slide, list).findIndex((_point, each) =>
    POINT_TEXTS.every((text) => !own[pointPath(list, each, text)]?.trim()),
  );
  return at === -1 ? null : at;
}

/** What is kept by path, where every point takes along what it had. */
function carried<Value>(
  own: Record<string, Value>,
  list: string,
  points: Point[],
): Record<string, Value> {
  const others = Object.entries(own).filter(
    ([path]) => !path.startsWith(`${list}[`),
  );
  const moved = points.flatMap(({ from }, at) => {
    const before = `${list}[${String(from)}].`;
    return Object.entries(own)
      .filter(([path]) => path.startsWith(before))
      .map(([path, value]): [string, Value] => [
        `${list}[${at}].${path.slice(before.length)}`,
        value,
      ]);
  });
  return Object.fromEntries([...others, ...moved]);
}

function inEveryLanguage<Value>(
  own: ByLanguage<Value>,
  change: (each: Record<string, Value>) => Record<string, Value>,
): ByLanguage<Value> {
  return Object.fromEntries(
    Object.entries(own).map(([language, each]) => [language, change(each)]),
  );
}

/** What is kept by whole point, each with the point it belongs to. */
function carriedParts<Value>(
  kept: Record<string, Value>,
  list: string,
  points: Point[],
): Record<string, Value> {
  const others = Object.entries(kept).filter(
    ([part]) => !part.startsWith(`${list}[`),
  );
  const own = points.flatMap(({ from }, at): [string, Value][] => {
    const own = kept[`${list}[${String(from)}]`];
    return own ? [[`${list}[${at}]`, own]] : [];
  });
  return Object.fromEntries([...others, ...own]);
}

/** The lists with these points; without an added text there is no list of them. */
function listsWith(
  { lists }: SlideWork,
  list: string,
  points: Point[],
): SlideWork["lists"] {
  if (list === ADDED_LIST && points.length === 0) {
    return Object.fromEntries(
      Object.entries(lists).filter(([name]) => name !== ADDED_LIST),
    );
  }
  return { ...lists, [list]: points.map(({ icon }) => icon) };
}

/** The slide with other points in a list: their words, sizes and styles go along. */
export function withPoints(
  slide: SlideWork,
  list: string,
  points: Point[],
): SlideWork {
  const carry = <Value>(own: ByLanguage<Value>): ByLanguage<Value> =>
    inEveryLanguage(own, (each) => carried(each, list, points));
  const labels = hasLabels(slide, list) ? [LABEL] : [];
  const texts = [...POINT_TEXTS, ...labels];
  const empty = Object.fromEntries(
    points.flatMap((_point, at) =>
      texts.map((text) => [pointPath(list, at, text), ""]),
    ),
  );
  return {
    ...slide,
    lists: listsWith(slide, list, points),
    texts: inEveryLanguage(carry(slide.texts), (each) =>
      Object.keys(each).length > 0 ? { ...empty, ...each } : each,
    ),
    sizes: carry(slide.sizes),
    look: {
      ...slide.look,
      texts: carry(slide.look.texts),
      words: carry(slide.look.words),
      moves: carriedParts(slide.look.moves, list, points),
      parts: carriedParts(slide.look.parts, list, points),
    },
  };
}

/** The points with the one at `at` one place further, by `step` 1 or -1. */
export function movedPoint(points: Point[], at: number, step: number): Point[] {
  const others = points.filter((_point, other) => other !== at);
  return [
    ...others.slice(0, at + step),
    ...points.slice(at, at + 1),
    ...others.slice(at + step),
  ];
}

/** Whether both slides have the same points with the same icons. */
export function samePoints(one: SlideWork, other: SlideWork): boolean {
  const names = new Set([
    ...Object.keys(one.lists),
    ...Object.keys(other.lists),
  ]);
  return [...names].every(
    (list) =>
      (one.lists[list] ?? []).join(" ") ===
        (other.lists[list] ?? []).join(" ") &&
      one.lists[list]?.length === other.lists[list]?.length,
  );
}
