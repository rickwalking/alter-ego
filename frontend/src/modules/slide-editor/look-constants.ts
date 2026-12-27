import type {
  Backdrop,
  Shade,
  SlideLabel,
  TextStyle,
} from "@/schemas/slide-look";

/** What a part of the look starts from, as the API fills it in. */
export const NEW_BACKDROP: Backdrop = {
  source: "picture",
  color: "#101418",
  color_to: "#2b3440",
  angle: 180,
  focus_x: null,
  focus_y: null,
  zoom: 100,
  brightness: 100,
  contrast: 100,
  saturation: 100,
  blur: 0,
  effect: "none",
};
export const NEW_SHADE: Shade = {
  color: "#000000",
  strength: 85,
  angle: 180,
  start: 30,
  end: 90,
};
export const NEW_LABEL: SlideLabel = { pt: "", en: "", color: "#e11d2e" };
export const PLAIN_TEXT: TextStyle = {
  weight: null,
  italic: null,
  color: null,
  align: null,
};

/** Where the template looks at a picture, in percent of what does not fit. */
export const PLAIN_FOCUS = { x: 50, y: 25 } as const;

export const LABEL_MAX_LENGTH = 28;

/** The colour a picker opens with when none was chosen. */
export const PICKER_START = "#ffffff";

/** What can be behind the texts, as keys of `slideEditor.look.sources`. */
export const BACKDROP_SOURCES = ["picture", "gradient", "flat"] as const;

/** The sides a text can keep to, as keys of `slideEditor.style.alignments`. */
export const ALIGNMENTS = ["left", "center", "right"] as const;

/** The letter weights offered, as keys of `slideEditor.style.weights`. */
export const WEIGHTS = ["300", "400", "500", "700", "900"] as const;

type Filter = Pick<
  Backdrop,
  "brightness" | "contrast" | "saturation" | "blur" | "effect"
>;
const UNFILTERED: Filter = {
  brightness: NEW_BACKDROP.brightness,
  contrast: NEW_BACKDROP.contrast,
  saturation: NEW_BACKDROP.saturation,
  blur: NEW_BACKDROP.blur,
  effect: NEW_BACKDROP.effect,
};

/** One-click filters, as keys of `slideEditor.look.filters`. */
export const FILTERS = {
  original: UNFILTERED,
  mono: { ...UNFILTERED, saturation: 0, contrast: 115 },
  vivid: { ...UNFILTERED, saturation: 145, contrast: 110 },
  soft: { ...UNFILTERED, saturation: 80, contrast: 85, brightness: 108 },
  dark: { ...UNFILTERED, brightness: 60 },
  blurred: { ...UNFILTERED, blur: 10 },
  led: { ...UNFILTERED, brightness: 125, saturation: 120, effect: "dots" },
} as const satisfies Record<string, Filter>;

/** Ready shades, as keys of `slideEditor.look.shades`; null is the template's own. */
export const SHADES = {
  automatic: null,
  bottom: NEW_SHADE,
  top: { ...NEW_SHADE, angle: 0 },
  whole: { ...NEW_SHADE, strength: 60, start: 0, end: 0 },
  none: { ...NEW_SHADE, strength: 0 },
} as const satisfies Record<string, Shade | null>;

const PERCENT = { min: 0, max: 100, unit: "%" };
const LEVEL = { min: 0, max: 200, unit: "%" };

/** What each slider can be set to. */
export const RANGES = {
  level: LEVEL,
  percent: PERCENT,
  zoom: { min: 100, max: 300, unit: "%" },
  blur: { min: 0, max: 20, unit: " px" },
  angle: { min: 0, max: 359, unit: "°" },
} as const;

/** How long the look rests before its texts are checked against what is behind them. */
export const READABILITY_DELAY_MS = 800;
