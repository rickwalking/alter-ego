import type { Backdrop, Shade } from "@/schemas/slide-look";
import { FILTERS, SHADES } from "../look-constants";
import type { FilterName, ShadeName } from "../types-look";

export const FILTER_NAMES = Object.keys(FILTERS) as FilterName[];
export const SHADE_NAMES = Object.keys(SHADES) as ShadeName[];

export function filterValues(name: FilterName): Partial<Backdrop> {
  return FILTERS[name];
}

/** The one-click filter these values are; null when a slider moved since. */
export function filterOf(backdrop: Backdrop): FilterName | null {
  const found = FILTER_NAMES.find((name) => {
    const { brightness, contrast, saturation, blur, effect } = FILTERS[name];
    return (
      brightness === backdrop.brightness &&
      contrast === backdrop.contrast &&
      saturation === backdrop.saturation &&
      blur === backdrop.blur &&
      effect === backdrop.effect
    );
  });
  return found ?? null;
}

/** The ready shade this one is; null when something of it was changed. */
export function shadeOf(shade: Shade | null): ShadeName | null {
  if (shade?.strength === 0) {
    return "none";
  }
  const found = SHADE_NAMES.find((name) => {
    const ready = SHADES[name];
    return ready === null || shade === null
      ? ready === shade
      : ready.angle === shade.angle &&
          ready.start === shade.start &&
          ready.end === shade.end &&
          ready.strength === shade.strength &&
          ready.color === shade.color;
  });
  return found ?? null;
}
