/** Where a text is on its slide, as the message that names it. */
export interface TextName {
  key: string;
  number: number;
}

const LISTS: ReadonlySet<string> = new Set([
  "summary_points",
  "features",
  "actions",
]);
const ITEM = /^(\w+)\[(\d+)\]\.(\w+)$/;
const ITEM_KEYS: Readonly<Record<string, string>> = {
  "summary_points.title": "point",
  "summary_points.body": "pointText",
  "summary_points.label": "pointLabel",
  "features.title": "point",
  "features.body": "pointText",
  "features.label": "pointLabel",
  "actions.title": "action",
  "actions.body": "actionText",
  "added.title": "added",
  "stats.value": "number",
  "stats.label": "numberLabel",
  "stats.detail": "numberText",
};

const NAMES: Readonly<Record<string, string>> = {
  heading: "title",
  closing_line: "closing",
  source_line: "source",
};

/** `heading` is the title, `features[1].body` the detail of the second point. */
export function textName(path: string): TextName {
  const item = ITEM.exec(path);
  if (!item) {
    if (LISTS.has(path)) {
      return { key: "points", number: 0 };
    }
    return { key: NAMES[path] ?? "text", number: 0 };
  }
  const [, list = "", at = "", field = ""] = item;
  return {
    key: ITEM_KEYS[`${list}.${field}`] ?? "text",
    number: Number(at) + 1,
  };
}
