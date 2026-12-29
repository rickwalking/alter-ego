import { readFileSync } from "node:fs";
import { join } from "node:path";

export type ThemeName = "neon" | "neutral" | "neutral-dark";
export type Rgba = [number, number, number, number];

const CSS = readFileSync(join(process.cwd(), "src/app/globals.css"), "utf8");
const NEUTRAL_SELECTOR = 'html[data-theme="neutral"]';
const NEON_CSS = CSS.slice(0, CSS.indexOf(NEUTRAL_SELECTOR));
const NEUTRAL_CSS = CSS.slice(CSS.indexOf(NEUTRAL_SELECTOR));
const DARK_CSS = CSS.slice(
  CSS.indexOf(`${NEUTRAL_SELECTOR}[data-appearance="dark"]`),
);
/** Where each theme looks for a token, before the personal one. */
const OWN_CSS: Readonly<Record<ThemeName, readonly string[]>> = {
  neon: [],
  neutral: [NEUTRAL_CSS],
  "neutral-dark": [DARK_CSS, NEUTRAL_CSS],
};
const HEX_LENGTH = 7;

function variable(name: string, theme: ThemeName): string {
  const pattern = new RegExp(`${name}:\\s*([^;]+);`);
  const value = [...OWN_CSS[theme], NEON_CSS]
    .map((css) => pattern.exec(css)?.[1])
    .find((each) => each !== undefined);
  if (value === undefined) {
    throw new Error(`${name} is not defined in globals.css`);
  }
  return value;
}

/** A color with every `var()` replaced by its value in the theme. */
export function resolveColor(color: string, theme: ThemeName = "neon"): string {
  const resolved = color.replace(/var\((--[\w-]+)\)/g, (_, name: string) =>
    variable(name, theme),
  );
  return resolved.includes("var(") ? resolveColor(resolved, theme) : resolved;
}

/** The channels of a hex, `rgb()` or `rgba()` color, variables included. */
export function parseColor(color: string, theme: ThemeName = "neon"): Rgba {
  const value = resolveColor(color, theme);
  const parts =
    value.startsWith("#") && value.length === HEX_LENGTH
      ? [1, 3, 5].map((at) => Number.parseInt(value.slice(at, at + 2), 16))
      : (value.match(/[\d.]+/g) ?? []).map(Number);
  const [r, g, b, a = 1] = parts;
  if (r === undefined || g === undefined || b === undefined) {
    throw new Error(`not a color: ${value}`);
  }
  return [r, g, b, a];
}

function over(top: Rgba, base: Rgba): Rgba {
  const mix = (i: 0 | 1 | 2): number =>
    top[i] * top[3] + base[i] * (1 - top[3]);
  return [mix(0), mix(1), mix(2), 1];
}

function luminance(color: Rgba): number {
  const lin = (value: number): number => {
    const c = value / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return (
    0.2126 * lin(color[0]) + 0.7152 * lin(color[1]) + 0.0722 * lin(color[2])
  );
}

/**
 * WCAG contrast of a text color. The first background is opaque; the others
 * are painted over it, in order.
 */
export function contrast(
  text: string,
  backgrounds: readonly [string, ...string[]],
  theme: ThemeName = "neon",
): number {
  const [base, ...layers] = backgrounds.map((each) => parseColor(each, theme));
  const bg = layers.reduce((below, layer) => over(layer, below), base!);
  const fg = over(parseColor(text, theme), bg);
  const [light, dark] = [luminance(fg), luminance(bg)].sort((a, b) => b - a);
  return (light! + 0.05) / (dark! + 0.05);
}
