import { describe, expect, it } from "vitest";

import nextConfig from "../../next.config";
import { BACKEND_PROXY_TIMEOUT_MS } from "./api";

/** The longest the backend takes for "Mais ideias" (IDEAS_TOTAL_SECONDS). */
const COVER_IDEAS_TOTAL_MS = 75_000;

describe("the Next.js proxy to the backend", () => {
  /** Scenario: The Next.js proxy waits longer than the backend */
  it("waits longer than the backend takes for the ideas", () => {
    expect(nextConfig.experimental?.proxyTimeout).toBe(
      BACKEND_PROXY_TIMEOUT_MS,
    );
    expect(BACKEND_PROXY_TIMEOUT_MS).toBeGreaterThan(COVER_IDEAS_TOTAL_MS);
  });
});
