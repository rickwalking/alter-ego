/** Gherkin: tests/features/studio-address-ae0697.feature */
import { afterEach, expect, it, vi } from "vitest";

const request = vi.hoisted(() => ({ host: "" }));
vi.mock("next/headers", () => ({
  headers: () => Promise.resolve(new Headers({ host: request.host })),
}));

import robots from "./robots";

const STUDIO = "studio.example.com";

afterEach(() => vi.unstubAllEnvs());

// Scenario: Search engines
it("keeps search engines out of the studio's own address only", async () => {
  vi.stubEnv("BUSINESS_PROFILE_KEY", "");
  vi.stubEnv("STUDIO_HOST", STUDIO);
  request.host = "owner.example.com";
  expect((await robots()).sitemap).toMatch(/sitemap\.xml$/);
  request.host = STUDIO;
  expect(await robots()).toEqual({ rules: { userAgent: "*", disallow: "/" } });
});
