/** Gherkin: tests/features/slide-look-ae0740.feature */
import { describe, expect, it } from "vitest";
import { NO_LOOK, type SlideLook } from "@/schemas/slide-look";
import type { SlideWork } from "@/schemas/slide-editor";
import { withMovedWords } from "./moved-words";
import { onTopOf, withText } from "./slides";

const PLACE = { slide: 1, language: "pt", path: "body" };

function styled(words: string, nth = 1): SlideLook {
  const style = { words, nth, bold: true, italic: null, color: "#ffe14d" };
  return { ...NO_LOOK, words: { pt: { body: [style] } } };
}

function after(
  look: SlideLook,
  before: string,
  now: string,
): [string, number] | null {
  const moved = withMovedWords(look, PLACE, [before, now]);
  const found = moved.words.pt?.body?.[0];
  return found ? [found.words, found.nth] : null;
}

/** Typing `letters` one by one at `at`, as a person does. */
function typed(slide: SlideWork, letters: string, at: number): SlideWork {
  return Array.from(letters).reduce((now, letter, count) => {
    const text = now.texts.pt?.body ?? "";
    const place = at + count;
    const next = text.slice(0, place) + letter + text.slice(place);
    return withText([now], PLACE, next)[0] ?? now;
  }, slide);
}

function slideOf(body: string, look: SlideLook): SlideWork {
  return {
    index: 1,
    texts: { pt: { body } },
    sizes: {},
    approved: false,
    look,
    lists: {},
  };
}

const styleOf = (slide?: SlideWork): unknown => slide?.look.words.pt?.body;

describe("styled words", () => {
  const text = "na vitrine há um piloto de vitrine novo";

  // Scenario: Typing before styled words
  it("keep their style when the same word is typed before them", () => {
    const slide = typed(
      slideOf(text, styled("vitrine", 2)),
      "Uma vitrine nova: ",
      0,
    );
    expect(slide.texts.pt?.body).toBe(`Uma vitrine nova: ${text}`);
    expect(styleOf(slide)).toMatchObject([{ words: "vitrine", nth: 3 }]);
  });

  it("keep their style when the same word is typed just before them", () => {
    const slide = typed(
      slideOf("vitrine nova", styled("vitrine")),
      "vitrine ",
      0,
    );
    expect(styleOf(slide)).toMatchObject([{ words: "vitrine", nth: 2 }]);
  });

  it("count one less when an equal word before them goes", () => {
    const now = text.replace("vitrine ", "");
    expect(after(styled("vitrine", 2), text, now)).toEqual(["vitrine", 1]);
    expect(after(styled("vitrine", 1), text, `${text} e vitrine`)).toEqual([
      "vitrine",
      1,
    ]);
  });

  // Scenario: Styled words that are deleted
  it.each([
    ["the second of two", "vitrine", 2, text.replace("de vitrine", "de")],
    ["everything", "vitrine", 2, ""],
    ["another text", "vitrine", 1, "outro texto, outra vitrine aqui"],
  ])("lose their style with %s", (_name, ...[words, nth, now]) => {
    expect(after(styled(words, nth), text, now)).toBeNull();
  });

  // Scenario: Typing inside styled words
  it.each([
    ["um dois três", "um doois três", "doois"],
    ["um dois três", "um dos três", "dos"],
    ["um dois três", "um doisx três", "dois"],
    ["um dois três", "um três", null],
    ["um dois três", "um dotrês", "do"],
    ["um dois três", "um do quatro", null],
    ["um dois três", "is três", "is"],
    ["um dois três", "seis três", null],
  ])("follow what is typed in them: %s to %s", (before, now, words) => {
    expect(after(styled("dois"), before, now)?.[0] ?? null).toBe(words);
  });

  it("do not mind signs of emphasis", () => {
    const look = styled("dois");
    const place = [text, `**${text}**`] as [string, string];
    expect(withMovedWords(look, PLACE, place)).toBe(look);
    expect(withMovedWords(NO_LOOK, PLACE, ["um", "dois"])).toBe(NO_LOOK);
  });

  it("find their place in the text another person saved", () => {
    const base = slideOf(text, NO_LOOK);
    const mine = slideOf(text, styled("vitrine", 2));
    const theirs = slideOf(`Uma vitrine: ${text}`, NO_LOOK);
    const [merged] = onTopOf([theirs], [base], [mine]);
    expect(styleOf(merged)).toMatchObject([{ words: "vitrine", nth: 3 }]);
  });
});
