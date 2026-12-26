/** Gherkin: tests/features/slide-reword-ae0709.feature */
import { describe, expect, it } from "vitest";
import { storedWords, wholeWords } from "./selection";

// Scenario: Words selected beside the slide
describe("whole words", () => {
  it.each([
    ["Quem recebe hoje", { start: 6, end: 8 }, "recebe"],
    ["Quem recebe hoje", { start: 5, end: 11 }, "recebe"],
    ["Quem recebe hoje", { start: 6, end: 13 }, "recebe hoje"],
    ["Ação já", { start: 1, end: 2 }, "Ação"],
    ["Um **fato** curto", { start: 6, end: 7 }, "fato"],
  ])("in %j from %j", (text, selected, words) => {
    const range = wholeWords(text, selected);
    expect(range && text.slice(range.start, range.end)).toBe(words);
  });

  it.each([
    [2, 3],
    [2, 5],
  ])("is nothing without a word (%i to %i)", (start, end) => {
    expect(wholeWords("Um **fato**", { start, end })).toBeNull();
  });
});

describe("the place in the stored text", () => {
  const stored = "A <strong>short</strong> fact.";

  it.each([
    [{ start: 0, end: 1 }, 0, "A"],
    [{ start: 4, end: 9 }, 10, "short"],
    [{ start: 2, end: 11 }, 2, "<strong>short</strong>"],
    [{ start: 3, end: 9 }, 2, "<strong>short"],
    [{ start: 12, end: 16 }, 25, "fact"],
    [{ start: 4, end: 16 }, 10, "short</strong> fact"],
  ])("from %j", (range, at, words) => {
    expect(storedWords(stored, range)).toEqual({
      start: at,
      end: at + words.length,
      words,
    });
  });

  it("counts a pictograph as one character", () => {
    expect(storedWords("😀 já foi", { start: 3, end: 5 })).toEqual({
      start: 2,
      end: 4,
      words: "já",
    });
    expect(storedWords("😀 já", null)).toEqual({
      start: 0,
      end: 4,
      words: "😀 já",
    });
  });
});
