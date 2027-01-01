/** Gherkin: tests/features/slide-colors-ae0758.feature */
import { describe, expect, it } from "vitest";
import { NO_LOOK, type SlideColors } from "@/schemas/slide-look";
import { NO_COLORS } from "../look-constants";
import type { DrawingContent } from "../types";
import { showColors } from "./live-colors";

const RED = "#ff0000";
const BLUE = "#0000ff";
const DRAWN =
  "--ink: var(--on-sun); --whose: var(--paper); --boxes: 1; --goiaba-funda: 2";
const DESIGN = `<div class="ig-slide-inner" style="${DRAWN}"></div>`;
const PAPER = '<section data-etiqueta-slide="1"></section>';

function pageOf(body: string): Document {
  return new DOMParser().parseFromString(body, "text/html");
}

function show(page: Document, colors: Partial<SlideColors> | null): string {
  const look = {
    ...NO_LOOK,
    colors: colors && { ...NO_COLORS, ...colors },
  };
  showColors(page, { look } as DrawingContent);
  return page.body.firstElementChild?.getAttribute("style") ?? "";
}

describe("the colours of a slide before they are saved", () => {
  // Scenario: The slide in the editor has the colours of the files
  it("leave the drawing of a design as it is when none is chosen", () => {
    const page = pageOf(DESIGN);
    expect(show(page, null).replace(/;$/, "")).toBe(DRAWN);
  });

  // Scenario: The slide in the editor has the colours of the files
  it("are set in the names the files use, and leave nothing behind", () => {
    const page = pageOf(DESIGN);
    const chosen = show(page, { text: RED, accent: BLUE, boxes: BLUE });
    expect(chosen).toContain(DRAWN);
    expect(chosen).toContain(`--text: ${RED}`);
    expect(chosen).toContain(`--accent: ${BLUE}`);
    expect(chosen).toContain(`--item-bg: ${BLUE}`);
    expect(show(page, null).replace(/;$/, "")).toBe(DRAWN);
  });

  // Scenario: The colours of a company's slide
  it("have the names of the paper template on its slides", () => {
    const page = pageOf(PAPER);
    const chosen = show(page, { text: RED, ground: BLUE });
    expect(chosen).toContain(`--ink: ${RED}`);
    expect(chosen).toContain(`--ground: ${BLUE}`);
    expect(chosen).not.toContain("--text");
    expect(show(page, null)).toBe("");
  });
});
