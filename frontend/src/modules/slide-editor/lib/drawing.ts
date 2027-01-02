import { PICTURE_QUERY, PICTURE_WIDTHS } from "@/constants/pictures";
import type { SlideDrawing } from "@/schemas/slide-editor";
import { DRAWING_FONT_FAMILIES, EDIT_ATTRIBUTE } from "../constants";
import type { DrawnDeck } from "../types";
import { PICTURE_STYLE } from "./frame-pictures";
import { HANDLE_STYLE } from "./move-handle";

const HTML_TYPE = "text/html";
const POINT_ICONS = ".feature-icon:not(.numbered-step), .summary-icon";
const POINT_LABELS = '[data-composition="tags"]';
const FONT_URL = /url\("?([^")]+)"?\)/g;
const SLIDE_PICTURE =
  /(\/editor\/files\/images\/(?:slide_\d+\.jpg|chosen\/[0-9a-f]+\.(?:jpg|webp))\?v=[\d-]+)(?=")/g;
const FONT_LINKS =
  'link[href^="https://fonts.googleapis.com/css2?"][href$="&display=block"]';
const OUTSIDE_FILES = 'link, script, base, meta[http-equiv="refresh"]';

/** The slide never scrolls, and the text to edit is outlined. */
const EDITING_STYLE = `
html, body { overflow: hidden !important; }
[${EDIT_ATTRIBUTE}][tabindex] { cursor: text; outline: 2px solid transparent; outline-offset: 6px; border-radius: 2px; min-width: 1ch; }
[${EDIT_ATTRIBUTE}][tabindex]:hover { outline-color: rgb(128 160 150 / 0.7); }
[${EDIT_ATTRIBUTE}][data-selected] { outline: 4px solid #2f9e80; }
.look-label, [data-art] { cursor: pointer; }
.added-item { display: flex !important; }
${HANDLE_STYLE}
${PICTURE_STYLE}`;

/** The part of `root` that holds `slide` directly under the parent of all slides. */
function branchOf(slide: Element, parent: Element): Element {
  let branch = slide;
  while (branch.parentElement && branch.parentElement !== parent) {
    branch = branch.parentElement;
  }
  return branch;
}

function sharedParent(slides: Element[]): Element | null {
  let parent = slides[0]?.parentElement ?? null;
  while (parent && !slides.every((slide) => parent?.contains(slide))) {
    parent = parent.parentElement;
  }
  return parent;
}

/** The body with one slide and everything that is not another slide. */
function bodyOf(page: Document, selector: string, position: number): string {
  const body = page.body.cloneNode(true) as HTMLElement;
  const slides = [...body.querySelectorAll(selector)];
  const parent = sharedParent(slides);
  slides.forEach((slide, other) => {
    if (parent && other !== position) {
      branchOf(slide, parent).remove();
    }
  });
  return body.innerHTML;
}

/** The stylesheets of the fonts a person chose; a template's own fonts are the page's. */
function chosenFonts(page: Document): string[] {
  return [...page.querySelectorAll<HTMLLinkElement>(FONT_LINKS)].map(
    (each) => each.href,
  );
}

/** Load the chosen fonts in a frame; one that is there stays as it is. */
export function addFonts(page: Document, addresses: string[]): void {
  const there = chosenFonts(page);
  for (const address of addresses.filter((each) => !there.includes(each))) {
    const link = page.createElement("link");
    link.rel = "stylesheet";
    link.href = address;
    page.head.append(link);
  }
}

/** Take a drawing apart, so that a frame shows one slide with the page's own fonts. */
export function takeApart(drawing: SlideDrawing, fonts: string): DrawnDeck {
  const page = new DOMParser().parseFromString(drawing.page, HTML_TYPE);
  const chosen = chosenFonts(page);
  page.querySelectorAll(OUTSIDE_FILES).forEach((each) => each.remove());
  const selector = drawing.slide_selector;
  const count = page.querySelectorAll(selector).length;
  const bodies = Array.from({ length: count }, (_none, position) =>
    bodyOf(page, selector, position),
  );
  for (const rules of [fonts, EDITING_STYLE]) {
    const style = page.createElement("style");
    style.textContent = rules;
    page.head.append(style);
  }
  page.body.replaceChildren();
  return {
    shell: `<!doctype html>${page.documentElement.outerHTML}`,
    bodies,
    fonts: chosen,
    selector,
    width: drawing.page_width,
    height: drawing.page_height,
    withoutPicture: drawing.without_picture,
    withoutOwnPicture: drawing.without_own_picture,
    backgrounds: drawing.backgrounds,
    palette: drawing.palette,
  };
}

/** The same drawing with small copies of the pictures, for where slides are small. */
export function withSmallPictures(drawing: DrawnDeck): DrawnDeck {
  const small = `$1&amp;${PICTURE_QUERY.WIDTH}=${PICTURE_WIDTHS.THUMB}`;
  return {
    ...drawing,
    bodies: drawing.bodies.map((body) => body.replace(SLIDE_PICTURE, small)),
  };
}

/** The texts one slide of a drawing shows. */
export function drawnPaths(body: string): Set<string> {
  const page = new DOMParser().parseFromString(body, HTML_TYPE);
  const texts = [...page.querySelectorAll(`[${EDIT_ATTRIBUTE}]`)];
  return new Set(texts.map((each) => each.getAttribute(EDIT_ATTRIBUTE) ?? ""));
}

/** Whether one slide of a drawing has icons beside its points. */
export function drawsIcons(body: string): boolean {
  const page = new DOMParser().parseFromString(body, HTML_TYPE);
  return page.querySelector(POINT_ICONS) !== null;
}

/** Whether one slide of a drawing has a handwritten label beside each point. */
export function drawsLabels(body: string): boolean {
  const page = new DOMParser().parseFromString(body, HTML_TYPE);
  return page.querySelector(POINT_LABELS) !== null;
}

function familyOf(rule: CSSFontFaceRule): string | undefined {
  const family = rule.style.getPropertyValue("font-family");
  const name = family.replaceAll(/["']/g, "").trim();
  return DRAWING_FONT_FAMILIES.find((each) => each === name);
}

function fontRules(sheet: CSSStyleSheet): string[] {
  const base = sheet.href ?? document.baseURI;
  return [...sheet.cssRules]
    .filter((rule) => rule instanceof CSSFontFaceRule && familyOf(rule))
    .map((rule) =>
      rule.cssText.replace(
        FONT_URL,
        (_match, url: string) => `url("${new URL(url, base).href}")`,
      ),
    );
}

/** The font rules of this page the drawings need, with addresses that work in a frame. */
export function pageFonts(): string {
  return [...document.styleSheets]
    .filter((sheet) => !sheet.href || sheet.href.startsWith(location.origin))
    .flatMap(fontRules)
    .join("\n");
}
