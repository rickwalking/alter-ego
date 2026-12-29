/** Gherkin: tests/features/small-studio-fixes-ae0785.feature */
import { describe, expect, it } from "vitest";
import pt from "./locales/pt.json";

const ENGLISH =
  /(?<!\{)\b(workflow|analytics|dashboard|outline|scores?|brief)\b/i;

interface Texts {
  [key: string]: string | Texts;
}

function texts(value: string | Texts, path: string): [string, string][] {
  return typeof value === "string"
    ? [[path, value]]
    : Object.entries(value).flatMap(([key, each]) =>
        texts(each, `${path}.${key}`),
      );
}

describe("the Portuguese studio", () => {
  // Scenario: A Portuguese screen has no English menu words
  it.each([
    ["common", pt.common],
    ["pageTitles", pt.pageTitles],
    ["workflow", pt.workflow],
    ["dashboard", pt.dashboard],
    ["create", pt.create],
    ["editorialWorkflow", pt.editorialWorkflow],
    ["blogEditorial", pt.blogEditorial],
  ] as [string, Texts][])("has no English menu word in %s", (name, group) => {
    const english = texts(group, name).filter(([, text]) => ENGLISH.test(text));
    expect(english).toEqual([]);
  });
});
