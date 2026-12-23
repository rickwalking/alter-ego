import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

/**
 * `next build` type-checks every root config the Docker image copies, but
 * `.dockerignore` leaves `tests/` out. A copied config that imports from there
 * builds in CI (full checkout) and breaks the production deploy (AE-0671).
 */
const FRONTEND_ROOT = path.resolve(__dirname, "../..");
const ROOT_CONFIG = /\.config\.(ts|mts)$/;
const IMPORTS_TESTS = /(?:from |import |import\()["']\.\/tests\//;

function ignoredPatterns(): RegExp[] {
  return readFileSync(path.join(FRONTEND_ROOT, ".dockerignore"), "utf8")
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line !== "" && !line.endsWith("/"))
    .map(
      (glob) =>
        new RegExp(`^${glob.replaceAll(".", "\\.").replaceAll("*", "[^/]*")}$`),
    );
}

function brokenConfigs(ignored: RegExp[]): string[] {
  return readdirSync(FRONTEND_ROOT)
    .filter((name) => ROOT_CONFIG.test(name))
    .filter((name) => !ignored.some((pattern) => pattern.test(name)))
    .filter((name) =>
      IMPORTS_TESTS.test(readFileSync(path.join(FRONTEND_ROOT, name), "utf8")),
    );
}

describe("docker build context", () => {
  it("copies no root config that imports from the ignored tests folder", () => {
    expect(brokenConfigs(ignoredPatterns())).toEqual([]);
  });

  it("reports the config that broke the deploy when it is not ignored", () => {
    expect(brokenConfigs([])).toContain("playwright.resilience.config.ts");
  });
});
