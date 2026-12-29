/** `data-theme` of a company deployment; its tokens live in `globals.css`. */
export const NEUTRAL_THEME = "neutral";

/** How a company's studio looks: light, dark, or as the device says. */
export const APPEARANCES = ["light", "dark", "system"] as const;
export type Appearance = (typeof APPEARANCES)[number];

/** Until somebody chooses, a studio looks as it always did. */
export const DEFAULT_APPEARANCE: Appearance = "light";
/** Cookie of the choice; the server reads it, so no page starts in the wrong colors. */
export const APPEARANCE_COOKIE = "appearance";
/** How long the choice is remembered: a year, in seconds. */
export const APPEARANCE_COOKIE_MAX_AGE = 60 * 60 * 24 * 365;

/** The appearance a cookie or an attribute names, else the default. */
export function appearanceOf(value: string | undefined): Appearance {
  return (
    APPEARANCES.find((appearance) => appearance === value) ?? DEFAULT_APPEARANCE
  );
}
