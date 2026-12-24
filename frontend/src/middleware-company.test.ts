/** Gherkin: tests/features/studio-per-deployment-ae0657.feature */
import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const verifyAccessToken = vi.fn<(token: string) => Promise<unknown>>();

vi.mock("@/modules/identity", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/modules/identity")>()),
  verifyAccessToken: (token: string) => verifyAccessToken(token),
}));

const { config, middleware } = await import("./middleware");

const ORIGIN = "http://localhost:3000";
const MAX_REDIRECTS = 5;

/** Follow the redirects of a signed-in visit; the last address is the page. */
async function landing(path: string, role: string): Promise<string> {
  verifyAccessToken.mockResolvedValue({ role });
  let at = path;
  for (let step = 0; step < MAX_REDIRECTS; step += 1) {
    const response = await middleware(
      new NextRequest(`${ORIGIN}${at}`, {
        headers: { cookie: "access_token=t" },
      }),
    );
    const next = response.headers.get("location");
    if (!next) {
      return at;
    }
    at = next.slice(ORIGIN.length);
  }
  return "redirect loop";
}

beforeEach(() => vi.stubEnv("BUSINESS_PROFILE_KEY", "seguros-de-vida"));
afterEach(() => vi.unstubAllEnvs());

describe("a signed-in user on a company deployment", () => {
  // Scenario: A viewer on a company deployment
  it.each(["/login", "/", "/dashboard/create", "/dashboard/chat"])(
    "leads a viewer from %s to the dashboard",
    async (path) => {
      expect(await landing(path, "viewer")).toBe("/dashboard");
    },
  );

  // Scenario: A viewer on a company deployment
  it("still refuses a viewer the other editor pages", async () => {
    expect(await landing("/dashboard/queue", "viewer")).toBe("/403");
    expect(await landing("/admin/users", "editor")).toBe("/403");
  });

  it("leads an editor from login to the create screen", async () => {
    expect(await landing("/login", "editor")).toBe("/dashboard/create");
  });

  // Scenario: Personal deployment looks the same
  it("keeps refusing a viewer the create screen on the personal one", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "pedro");
    expect(await landing("/dashboard/create", "viewer")).toBe("/403");
    expect(await landing("/login", "viewer")).toBe("/dashboard/chat");
  });
});

describe("the addresses the middleware sees", () => {
  // Scenario: Only listed pages and files are served
  it.each([
    "/about-pedro.jpg",
    "/carousel-spacex/index.html",
    "/sitemap.xml",
    "/blog",
  ])("includes %s", (path) => {
    const [matcher = ""] = config.matcher;
    expect(new RegExp(`^${matcher}$`).test(path)).toBe(true);
  });
});
