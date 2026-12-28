import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";

/** Gherkin: tests/features/loading-signs-studio-ae0771.feature. */

const SOURCE_DIR = join(process.cwd(), "src");
const NEEDED = ["errorTitle", "errorDescription", "tryAgain"];
const USE = /<RouteErrorView\b[^]*?\/>/g;
const NAMESPACE = /namespace="([^"]+)"/;

/** The namespace of each use; null when it is not a plain text. */
function usedNamespaces(source: string): (string | null)[] {
  return [...source.matchAll(USE)].map(
    ([use]) => NAMESPACE.exec(use)?.[1] ?? null,
  );
}

/** The keys an error page needs and the messages do not have. */
function missingKeys(messages: object, namespace: string): string[] {
  const section: unknown = namespace
    .split(".")
    .reduce<unknown>(
      (level, key) => (level as Record<string, unknown> | undefined)?.[key],
      messages,
    );
  const texts = (section ?? {}) as Record<string, unknown>;
  return NEEDED.filter((key) => typeof texts[key] !== "string");
}

const inUse = readdirSync(SOURCE_DIR, { recursive: true, encoding: "utf8" })
  .filter((file) => file.endsWith(".tsx") && !file.endsWith(".test.tsx"))
  .flatMap((file) =>
    usedNamespaces(readFileSync(join(SOURCE_DIR, file), "utf8")),
  );

// Scenario: Every error page has its words
describe("the words of the error pages", () => {
  it("finds the error pages, each with a plain namespace", () => {
    expect(inUse).toEqual(expect.arrayContaining(["chat", "knowledge"]));
    expect(inUse).not.toContain(null);
  });

  it.each(inUse)("has every text of %s in both languages", (namespace) => {
    expect(missingKeys(en, namespace ?? "")).toEqual([]);
    expect(missingKeys(pt, namespace ?? "")).toEqual([]);
  });

  it("notices a namespace without a text, and one that is no plain text", () => {
    const messages = { page: { errorTitle: "a", errorDescription: "b" } };
    expect(missingKeys(messages, "page")).toEqual(["tryAgain"]);
    expect(missingKeys(messages, "other")).toEqual(NEEDED);
    expect(usedNamespaces("<RouteErrorView namespace={name} />")).toEqual([
      null,
    ]);
  });
});
