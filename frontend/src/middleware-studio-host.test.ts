/** Gherkin: tests/features/studio-address-ae0697.feature */
import { NextRequest, type NextResponse } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const verifyAccessToken = vi.fn<(token: string) => Promise<unknown>>();

vi.mock("@/modules/identity", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/modules/identity")>()),
  verifyAccessToken: (token: string) => verifyAccessToken(token),
}));

const { middleware } = await import("./middleware");

const STUDIO = "studio.example.com";
const OWNER = "owner.example.com";
const COMPANY = "seguros-teste";
const CREATE = "/dashboard/create";
const MEMBER = { role: "editor", company: COMPANY };
const FORWARDED = "x-middleware-request-x-studio-company";

interface Visit {
  host?: string;
  session?: { role: string; company?: string } | null;
  choice?: string;
}

function visit(
  path: string,
  { host = STUDIO, session, choice }: Visit = {},
): Promise<NextResponse> {
  verifyAccessToken.mockResolvedValue(session ?? null);
  const cookies = [
    ...(session === undefined ? [] : ["access_token=t"]),
    ...(choice ? [`studio_company=${choice}`] : []),
  ];
  return middleware(
    new NextRequest(`https://${host}${path}`, {
      headers: { host, cookie: cookies.join("; ") },
    }),
  );
}

function target(response: NextResponse): string | null {
  const location = response.headers.get("location");
  return location === null ? null : new URL(location).pathname;
}

beforeEach(() => {
  vi.stubEnv("BUSINESS_PROFILE_KEY", "");
  vi.stubEnv("BUSINESS_PROFILE_TENANTS", COMPANY);
  vi.stubEnv("STUDIO_HOST", STUDIO);
});
afterEach(() => vi.unstubAllEnvs());

describe("the studio's own address", () => {
  // Scenario: A visitor of the studio address
  it("asks a visitor to sign in", async () => {
    expect(target(await visit(CREATE))).toBe("/login");
    for (const open of ["/login", "/auth/logout", "/auth/login", "/403"]) {
      expect((await visit(open)).status).toBe(200);
    }
  });

  // Scenario: The owner's site is not there
  it.each([
    "/",
    "/blog",
    "/blog/a-post",
    "/carousels",
    "/chat",
    "/book",
    "/partners",
    "/privacy-policy",
    "/admin/users",
    "/dashboard",
    "/dashboard/chat",
    "/dashboard/queue",
    "/a-page-of-tomorrow",
  ])("leads %s to the studio", async (path) => {
    expect(target(await visit(path))).toBe(CREATE);
    expect(target(await visit(path, { session: MEMBER }))).toBe(CREATE);
  });

  // Scenario: The owner's site is not there
  it.each(["/sitemap.xml", "/og-image.png", "/icon.svg", "/%62log"])(
    "has no %s",
    async (path) => {
      expect((await visit(path)).status).toBe(404);
    },
  );

  // Scenario: Search engines
  it.each(["/robots.txt", "/company-icon.svg"])("has %s", async (path) => {
    expect((await visit(path)).status).toBe(200);
  });

  // Scenario: A company's user signs in
  it.each([STUDIO, `${STUDIO}:443`, STUDIO.toUpperCase()])(
    "opens the company's studio at %s",
    async (host) => {
      const response = await visit(CREATE, { host, session: MEMBER });
      expect(target(response)).toBeNull();
      expect(response.headers.get(FORWARDED)).toBe(COMPANY);
      expect(target(await visit("/login", { host, session: MEMBER }))).toBe(
        CREATE,
      );
    },
  );

  // Scenario: Anyone else who is signed in
  it.each([
    { session: { role: "admin" } },
    { session: { role: "admin" }, choice: COMPANY },
    { session: { role: "editor" } },
    { session: { role: "editor", company: "no-longer-served" } },
  ])("refuses %j, who may sign in as another user", async (who) => {
    expect(target(await visit(CREATE, who))).toBe("/403");
    const login = await visit("/login", who);
    expect(login.status).toBe(200);
    expect(target(login)).toBeNull();
  });

  // Scenario: Anyone else who is signed in
  it("clears a session that is not valid", async () => {
    const response = await visit(CREATE, { session: null });
    expect(target(response)).toBe("/login");
    expect(response.headers.get("set-cookie")).toMatch(/access_token=;/);
  });
});

describe("every other address", () => {
  // Scenario: The owner's address
  // Scenario: No studio address
  it.each([
    [STUDIO, OWNER],
    [STUDIO, `not-${STUDIO}`],
    [STUDIO, `${STUDIO}.evil.example`],
    ["", STUDIO],
  ])("with the studio at %j, %s is the owner's site", async (studio, host) => {
    vi.stubEnv("STUDIO_HOST", studio);
    for (const path of ["/", "/blog", "/chat"]) {
      const response = await visit(path, { host });
      expect(response.status).toBe(200);
      expect(target(response)).toBeNull();
    }
    const admin = { host, session: { role: "admin" } };
    expect(target(await visit("/dashboard/queue", admin))).toBeNull();
  });
});
