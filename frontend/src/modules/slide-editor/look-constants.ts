import { HTTP_STATUS } from "@/constants/api";
import { IMAGE_STYLES } from "@/constants/create";
import type {
  Backdrop,
  PartColors,
  Shade,
  SlideColors,
  SlideLabel,
  TextStyle,
} from "@/schemas/slide-look";

/** What a part of the look starts from, as the API fills it in. */
export const NEW_BACKDROP: Backdrop = {
  source: "picture",
  picture: null,
  credit: null,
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
export const NO_COLORS: SlideColors = {
  text: null,
  accent: null,
  boxes: null,
  ground: null,
};

/** A button beside the name of a point. */
export const POINT_TOOL =
  "flex size-11 items-center justify-center rounded-md hover:bg-neon-cyan-dim disabled:cursor-not-allowed disabled:opacity-40 lg:size-9";

/** What can have a colour of its own in one item, as keys of `slideEditor.itemColors`. */
export const ITEM_COLORS = ["accent", "boxes"] as const;
export const PLAIN_ITEM: PartColors = { accent: null, boxes: null };

/** The parts of a slide that take a colour, as keys of `slideEditor.look.colors`. */
export const COLORED_PARTS = {
  picture: ["text", "accent", "boxes"],
  paper: ["ground", "text", "accent", "boxes"],
} as const;

export const PLAIN_TEXT: TextStyle = {
  family: null,
  weight: null,
  italic: null,
  color: null,
  align: null,
};

/** Another picture is seen whole again, where the template looks at it. */
export const NEW_PLACE: Partial<Backdrop> = {
  source: "picture",
  credit: null,
  focus_x: null,
  focus_y: null,
  zoom: NEW_BACKDROP.zoom,
};

/** Where a picture can come from, as the API names it. */
export const PICTURE_SOURCES = [
  "this_carousel",
  "other_carousels",
  "covers",
  "photos",
] as const;

/** In the place of a carousel's id: the cover of one that does not exist yet. */
export const NEW_COVER = "new-cover";

/** The libraries of free photos, beside the places above. */
export const PHOTO_LIBRARY = "library";
export const PICTURE_PLACES = [...PICTURE_SOURCES, PHOTO_LIBRARY] as const;

/** What each library of free photos is called, and its own site. */
export const PHOTO_SOURCES: Readonly<
  Record<string, { name: string; site: string }>
> = {
  commons: {
    name: "Wikimedia Commons",
    site: "https://commons.wikimedia.org",
  },
  pexels: { name: "Pexels", site: "https://www.pexels.com" },
  pixabay: { name: "Pixabay", site: "https://pixabay.com" },
  openverse: { name: "Openverse", site: "https://openverse.org" },
  nasa: { name: "NASA", site: "https://images.nasa.gov" },
  cleveland: {
    name: "Cleveland Museum of Art",
    site: "https://www.clevelandart.org/art/collection/search",
  },
};
/** All libraries at once. */
export const EVERY_SOURCE = "all";
/** Openverse asks to be named as the search that was used. */
export const OPENVERSE = "openverse";
/** The code of a library that takes no more searches for now. */
export const PHOTOS_USED_UP = "photos_used_up";

/** How long a name to look for can be. */
export const PHOTO_NAME = { min: 2, max: 100 } as const;

/** How pictures to choose from stand beside each other. */
export const PICTURE_GRID =
  "grid grid-cols-3 gap-2 sm:grid-cols-4 lg:grid-cols-6 lg:gap-3";

/** The files that can be sent. */
export const PICTURE_TYPES = "image/jpeg,image/png,image/webp";

/** Why no picture came, as keys of `slideEditor.pictureChoice.problems`. */
export const PICTURE_PROBLEMS = {
  tooLarge: [
    "creator_asset_too_large",
    "creator_asset_dimensions_exceeded",
    "creator_asset_pixel_budget_exceeded",
    "creator_asset_decompression_bomb",
    HTTP_STATUS.PAYLOAD_TOO_LARGE,
  ],
  notAPicture: [
    "creator_asset_empty",
    "creator_asset_mime_not_allowed",
    "creator_asset_magic_bytes_mismatch",
    "creator_asset_decode_failed",
    "creator_asset_animated",
    "creator_asset_truncated",
  ],
  gone: [HTTP_STATUS.NOT_FOUND],
  notFree: ["photo_not_free"],
  unreachable: ["photos_unreachable"],
  usedUp: [PHOTOS_USED_UP],
  tooOften: [HTTP_STATUS.TOO_MANY_REQUESTS],
  failed: [],
} as const;

/** Who draws, as the studio's team names the role. */
export const DESIGNER = "design";

export const WISH_LENGTH = { min: 3, max: 600 } as const;

/** From how few pictures left the page says so. */
export const FEW_LEFT = 5;

/** The styles a picture can be drawn in, as keys of `slideEditor.askPicture.styles`. */
export const PICTURE_STYLES = Object.values(IMAGE_STYLES);

/** Why no picture was drawn, as keys of `slideEditor.askPicture.problems`. */
export const REQUEST_PROBLEMS = [
  "picture_not_drawn_here",
  "wish_not_read",
  "not_drawn",
  "interrupted",
  "picture_under_way",
  "too_many_pictures_waiting",
  "no_pictures_left",
  "waiting_for_pictures",
  "company_image_limit_reached",
  "company_request_limit_reached",
  "companies_limit_reached",
] as const;

/** A sent photo is made smaller until it covers a slide in the large files. */
export const PHOTO_ENOUGH = { width: 2160, height: 2700 } as const;
export const PHOTO_QUALITY = 0.92;
/** In bytes: a photo no larger than a slide and this light is not touched. */
export const PHOTO_SENT_AS_IT_IS = 2_000_000;

/** Where the template looks at a picture, in percent of what does not fit. */
export const PLAIN_FOCUS = { x: 50, y: 25 } as const;

export const LABEL_MAX_LENGTH = 28;

/** The list of colours every picker offers first. */
export const PALETTE_ID = "slide-editor-palette";
/** How many of them. */
export const PALETTE_LENGTH = 16;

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
