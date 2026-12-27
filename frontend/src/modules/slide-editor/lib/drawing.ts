import type { SlideDrawing } from "@/schemas/slide-editor";
import { DRAWING_FONT_FAMILIES, EDIT_ATTRIBUTE } from "../constants";
import type { DrawnDeck } from "../types";

const HTML_TYPE = "text/html";
const FONT_URL = /url\("?([^")]+)"?\)/g;
const OUTSIDE_FILES = 'link, script, base, meta[http-equiv="refresh"]';

/** The slide never scrolls, and the text to edit is outlined. */
const EDITING_STYLE = `
html, body { overflow: hidden !important; }
[${EDIT_ATTRIBUTE}][tabindex] { cursor: text; outline: 2px solid transparent; outline-offset: 6px; border-radius: 2px; min-width: 1ch; }
[${EDIT_ATTRIBUTE}][tabindex]:hover { outline-color: rgb(128 160 150 / 0.7); }
[${EDIT_ATTRIBUTE}][data-selected] { outline: 4px solid #2f9e80; }
`;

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

/** Take a drawing apart, so that a frame shows one slide with the page's own fonts. */
export function takeApart(drawing: SlideDrawing, fonts: string): DrawnDeck {
  const page = new DOMParser().parseFromString(drawing.page, HTML_TYPE);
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
    selector,
    width: drawing.page_width,
    height: drawing.page_height,
    withoutPicture: drawing.without_picture,
    backgrounds: drawing.backgrounds,
  };
}

/** The texts one slide of a drawing shows. */
export function drawnPaths(body: string): Set<string> {
  const page = new DOMParser().parseFromString(body, HTML_TYPE);
  const texts = [...page.querySelectorAll(`[${EDIT_ATTRIBUTE}]`)];
  return new Set(texts.map((each) => each.getAttribute(EDIT_ATTRIBUTE) ?? ""));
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
