import { defineConfig, devices } from "@playwright/test";
import { APP_SERVERS, appUrl } from "./tests/e2e/helpers/app-servers";
import { FAKE_BACKEND } from "./tests/e2e/helpers/fake-backend";

const BUILD_AND_START_TIMEOUT_MS = 600_000;
const START = "npm run start -- -p";

interface AppServer {
  port: number;
  env: Record<string, string>;
}

/** Playwright starts the servers in order, so only the first one builds. */
function webServer({ port, env }: AppServer, command: string) {
  return {
    command: `${command} ${port}`,
    url: `${appUrl({ port })}/robots.txt`,
    env: {
      API_BASE_URL: `http://${FAKE_BACKEND.HOST}:${FAKE_BACKEND.PORT}`,
      ...env,
    },
    reuseExistingServer: !process.env.CI,
    stdout: "ignore" as const,
    stderr: "pipe" as const,
    timeout: BUILD_AND_START_TIMEOUT_MS,
  };
}

/**
 * Suites of the public pages that work without a backend. They have their own
 * config because they need production servers (dev compile time would hide a
 * slow render) whose backend is the fake one each test starts, or deliberately
 * does not start.
 */
export default defineConfig({
  testDir: "./tests/e2e",
  testMatch:
    /(home-resilience|booking|partners|site-copy|launch-homepage|public-menu|latest-carousels|chat-services|chat-call-times|link-previews|saved-covers)\.spec\.ts/,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  workers: 1,
  reporter: "list",
  use: {
    ...devices["Desktop Chrome"],
    baseURL: appUrl(APP_SERVERS.UNCONFIGURED),
    screenshot: "only-on-failure",
  },
  webServer: [
    webServer(APP_SERVERS.UNCONFIGURED, `npm run build && ${START}`),
    webServer(APP_SERVERS.CONFIGURED, START),
    webServer(APP_SERVERS.COMPANY, START),
  ],
});
