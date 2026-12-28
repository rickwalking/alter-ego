import type { PartColors, SlideLook } from "@/schemas/slide-look";
import { ITEM_COLORS, PLAIN_ITEM } from "../look-constants";
import type { ItemColor } from "../types-look";
import { elementsOf } from "./moves";

/** What is drawn in each colour: icons, numbers and boxes to tick, and what is filled. */
const DRAWN: Record<ItemColor, string> = {
  accent:
    ".feature-icon, .summary-icon, .pov-check-icon, .added-icon, .art .box",
  boxes: ".feature-item, .summary-item, .added-item, .art > .label",
};

/** The colours an item of a drawn slide can have: only those something is drawn in. */
export function itemColors(body: string, item: string): ItemColor[] {
  const page = new DOMParser().parseFromString(body, "text/html");
  const drawn = elementsOf(page, item);
  return ITEM_COLORS.filter((color) =>
    drawn.some(
      (each) =>
        each.matches(DRAWN[color]) || each.querySelector(DRAWN[color]) !== null,
    ),
  );
}

export function colorsOfItem(look: SlideLook, item: string): PartColors {
  return look.parts[item] ?? PLAIN_ITEM;
}

/** The look with an item in other colours; one without any is the slide's again. */
export function withItemColors(
  look: SlideLook,
  item: string,
  change: Partial<PartColors>,
): SlideLook {
  const own = { ...colorsOfItem(look, item), ...change };
  const others = Object.entries(look.parts).filter(([each]) => each !== item);
  const isPlain = ITEM_COLORS.every((color) => own[color] === null);
  return {
    ...look,
    parts: Object.fromEntries(isPlain ? others : [...others, [item, own]]),
  };
}
