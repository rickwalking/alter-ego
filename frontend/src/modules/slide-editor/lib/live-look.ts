import type { Backdrop, SlideLook } from "@/schemas/slide-look";
import { PLAIN_FOCUS } from "../look-constants";

/** The pictures of a slide a person can change. */
export const PICTURE_PLACES = [
  ".slide-artwork img",
  ".pov-hook-photo img",
  ".slide-1-bg-img img",
  ".slide-hero-bg-img img",
  ".print-photo img",
].join(", ");
/** What a company's slide draws where a photo can go. */
const DRAWN_OBJECT = "[data-art]";
/** What the slide says when a generated picture takes the place of its drawing. */
const WITH_PICTURE = "[data-picture]";
const PREVIEWED = [
  "object-position",
  "transform-origin",
  "transform",
  "filter",
];
const FULL = 100;
/** The export draws a blurred picture a little larger, to hide its soft edges. */
const BLUR_GROWTH = 0.004;

function stylesOf(backdrop: Backdrop): Record<string, string> {
  const { focus_x, focus_y, zoom, brightness, contrast, saturation, blur } =
    backdrop;
  const focus = `${focus_x ?? PLAIN_FOCUS.x}% ${focus_y ?? PLAIN_FOCUS.y}%`;
  const moved = focus_x !== null || focus_y !== null;
  return {
    ...(moved && { "object-position": focus }),
    "transform-origin": focus,
    transform: `scale(${(zoom / FULL) * (1 + blur * BLUR_GROWTH)})`,
    filter: `brightness(${brightness}%) contrast(${contrast}%) saturate(${saturation}%) blur(calc(${blur} * var(--px, 1px)))`,
  };
}

/** Whether a drawn slide has a place for a picture. */
export function hasPicturePlace(body: string): boolean {
  const page = new DOMParser().parseFromString(body, "text/html");
  return page.querySelector(`${PICTURE_PLACES}, ${DRAWN_OBJECT}`) !== null;
}

/** Whether a generated picture belongs in the place of the slide's drawing. */
export function printsPicture(body: string): boolean {
  const page = new DOMParser().parseFromString(body, "text/html");
  return page.querySelector(WITH_PICTURE) !== null;
}

/** Whether the slide is made without a picture, so that only a photo can be put there. */
export function drawsItsOwn(body: string): boolean {
  const page = new DOMParser().parseFromString(body, "text/html");
  return page.querySelector(DRAWN_OBJECT) !== null && !printsPicture(body);
}

/** Move and filter the picture at once; the drawing that follows shows the same. */
export function showPicture(page: Document, { backdrop }: SlideLook): void {
  const styles = backdrop?.source === "picture" ? stylesOf(backdrop) : {};
  page.querySelectorAll<HTMLElement>(PICTURE_PLACES).forEach((picture) => {
    PREVIEWED.forEach((name) => picture.style.removeProperty(name));
    Object.entries(styles).forEach(([name, value]) => {
      picture.style.setProperty(name, value, "important");
    });
  });
}
