/** Gherkin: tests/features/slide-look-ae0740.feature */
import { describe, expect, it } from "vitest";
import { NO_LOOK, type Shade, type SlideLook } from "@/schemas/slide-look";
import {
  NEW_BACKDROP,
  NEW_LABEL,
  NEW_SHADE,
  PLAIN_TEXT,
} from "../look-constants";
import type { TextPart } from "../types";
import {
  hasLook,
  isBold,
  lookKey,
  needsLook,
  styledWords,
  withParts,
  withWordStyle,
  wordStyle,
} from "./look";
import { showPicture } from "./live-look";
import { filterOf, shadeOf } from "./look-presets";

const PLACE = { slide: 1, language: "pt", path: "heading" };

function part(text: string, words: string, from = 0): TextPart {
  const start = text.indexOf(words, from);
  return { ...PLACE, text, start, end: start + words.length };
}

describe("looks", () => {
  it("are the same whatever the order of their parts", () => {
    const { shade, ...rest } = { ...NO_LOOK, shade: NEW_SHADE };
    const turned = Object.fromEntries(Object.entries(shade).reverse());
    expect(lookKey({ shade: turned as Shade, ...rest })).toBe(
      lookKey({ ...rest, texts: { pt: {} }, shade }),
    );
    expect(
      hasLook({ ...NO_LOOK, texts: { pt: { heading: PLAIN_TEXT } } }),
    ).toBe(false);
  });

  it("have no part that is back at its start", () => {
    const look = withParts(NO_LOOK, {
      backdrop: NEW_BACKDROP,
      label: NEW_LABEL,
      shade: NEW_SHADE,
    });
    expect(look).toEqual({ ...NO_LOOK, shade: NEW_SHADE });
    expect(needsLook(look)).toBe(true);
    expect(needsLook(NO_LOOK)).toBe(false);
  });

  it("know their filter and shade until something moves", () => {
    expect(filterOf({ ...NEW_BACKDROP, zoom: 200 })).toBe("original");
    expect(filterOf({ ...NEW_BACKDROP, brightness: 60 })).toBe("dark");
    expect(filterOf({ ...NEW_BACKDROP, brightness: 61 })).toBeNull();
    expect(shadeOf(null)).toBe("automatic");
    expect(shadeOf(NEW_SHADE)).toBe("bottom");
    expect(shadeOf({ ...NEW_SHADE, strength: 0, angle: 77 })).toBe("none");
    expect(shadeOf({ ...NEW_SHADE, angle: 77 })).toBeNull();
  });
});

describe("words", () => {
  // Scenario: The same words twice
  it("are told apart by which of them they are", () => {
    const text = "sim, **sim** e sim";
    const second = { words: "sim", nth: 2 };
    expect(styledWords(part(text, "sim", 5))).toEqual(second);
    expect(styledWords(part(text, "**sim** ", 5))).toEqual(second);
    const look = withWordStyle(NO_LOOK, part(text, "sim", 5), {
      color: "#ff0000",
    });
    expect(wordStyle(look, part(text, "sim")).color).toBeNull();
    expect(wordStyle(look, part(text, "sim", 5)).color).toBe("#ff0000");
  });

  it("are bold by their signs until a person says otherwise", () => {
    const bold = part("um **dois** três", "dois");
    expect(isBold(wordStyle(NO_LOOK, bold), bold)).toBe(true);
    const look = withWordStyle(NO_LOOK, bold, { bold: false });
    expect(isBold(wordStyle(look, bold), bold)).toBe(false);
  });

  it("lose a style that is taken away, and one whose words are gone", () => {
    const styled = withWordStyle(NO_LOOK, part("um dois", "dois"), {
      italic: true,
    });
    const other = withWordStyle(styled, part("um três", "um"), { bold: true });
    expect(other.words.pt?.heading?.map(({ words }) => words)).toEqual(["um"]);
    const none = withWordStyle(other, part("um três", "um"), { bold: null });
    expect(hasLook(none)).toBe(false);
  });
});

describe("the picture on the page", () => {
  // Scenario: The picture follows the slider at once
  it("moves with the look and goes back with it", () => {
    const page = document.implementation.createHTMLDocument();
    page.body.innerHTML = '<div class="slide-artwork"><img /></div>';
    const picture = page.querySelector("img");
    const look: SlideLook = {
      ...NO_LOOK,
      backdrop: { ...NEW_BACKDROP, zoom: 150, focus_x: 10, saturation: 0 },
    };
    showPicture(page, look);
    expect(picture?.style.transform).toBe("scale(1.5)");
    expect(picture?.style.getPropertyValue("object-position")).toBe("10% 25%");
    expect(picture?.style.filter).toContain("saturate(0%)");
    showPicture(page, NO_LOOK);
    expect(picture?.style.transform).toBe("");
  });
});
