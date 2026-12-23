/** Gherkin: tests/features/studio-per-deployment-ae0657.feature */
import type { AbstractIntlMessages } from "next-intl";
import { describe, expect, it } from "vitest";
import companyEn from "./locales/company/en.json";
import companyPt from "./locales/company/pt.json";
import en from "./locales/en.json";
import pt from "./locales/pt.json";
import { companyMessages } from "./company-messages";

const PERSONAL_WORDING = /pedro|marins|alter.?ego|neon|radar ia/i;

function texts(messages: AbstractIntlMessages, path = ""): [string, string][] {
  return Object.entries(messages).flatMap(([key, value]) => {
    const at = path ? `${path}.${key}` : key;
    return typeof value === "string"
      ? [[at, value] satisfies [string, string]]
      : texts(value, at);
  });
}

describe.each([
  ["pt", pt, companyPt],
  ["en", en, companyEn],
])("the %s text of a company deployment", (_, base, company) => {
  // Scenario: A company deployment shows no personal identity
  it("has no personal name, brand or theme wording", () => {
    const personal = texts(companyMessages(base, company)).filter(([, text]) =>
      PERSONAL_WORDING.test(text),
    );
    expect(personal).toEqual([]);
  });

  it("catches personal wording, so the check can fail", () => {
    expect(texts(base).some(([, text]) => PERSONAL_WORDING.test(text))).toBe(
      true,
    );
  });

  it("only overrides text that exists", () => {
    const known = new Set(texts(base).map(([key]) => key));
    const unknown = texts(company).filter(([key]) => !known.has(key));
    expect(unknown).toEqual([]);
  });

  it("keeps every other text", () => {
    const messages = companyMessages(base, company);
    expect(messages.workflow).toEqual(base.workflow);
    expect(messages).not.toHaveProperty("home");
  });
});
