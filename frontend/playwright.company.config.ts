import { defineConfig, devices } from "@playwright/test";

const RUN_TIMEOUT_MS = 50 * 60_000;
const ACTION_TIMEOUT_MS = 30_000;

/**
 * The rehearsal on a running company deployment. It writes a real carousel, so
 * nothing here starts a server and no other suite includes it.
 */
export default defineConfig({
  testDir: "./tests/e2e",
  testMatch: /company-rehearsal\.spec\.ts/,
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: RUN_TIMEOUT_MS,
  reporter: "line",
  use: {
    ...devices["Desktop Chrome"],
    baseURL: process.env.REHEARSAL_URL,
    locale: "pt-BR",
    acceptDownloads: true,
    actionTimeout: ACTION_TIMEOUT_MS,
    screenshot: "only-on-failure",
  },
});
