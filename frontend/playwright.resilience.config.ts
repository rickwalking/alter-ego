import { defineConfig, devices } from "@playwright/test";
import { FAKE_BACKEND } from "./tests/e2e/helpers/fake-backend";

const APP_PORT = 3107;
const APP_URL = `http://localhost:${APP_PORT}`;
const BUILD_AND_START_TIMEOUT_MS = 600_000;

/**
 * Homepage resilience suite. It has its own config because it needs a
 * production server (dev compile time would hide a slow render) whose backend
 * is the fake one each test starts, or deliberately does not start.
 */
export default defineConfig({
  testDir: "./tests/e2e",
  testMatch: /home-resilience\.spec\.ts/,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  workers: 1,
  reporter: "list",
  use: {
    ...devices["Desktop Chrome"],
    baseURL: APP_URL,
    screenshot: "only-on-failure",
  },
  webServer: {
    command: `npm run build && npm run start -- -p ${APP_PORT}`,
    url: `${APP_URL}/robots.txt`,
    env: { API_BASE_URL: `http://${FAKE_BACKEND.HOST}:${FAKE_BACKEND.PORT}` },
    reuseExistingServer: !process.env.CI,
    stdout: "ignore",
    stderr: "pipe",
    timeout: BUILD_AND_START_TIMEOUT_MS,
  },
});
