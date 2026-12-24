/** Gherkin: tests/features/company-logins-ae0692.feature */
import { NextRequest, type NextResponse } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const verifyAccessToken = vi.fn<(token: string) => Promise<unknown>>();

vi.mock("@/modules/identity", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/modules/identity")>()),
  verifyAccessToken: (token: string) => verifyAccessToken(token),
}));

const { middleware } = await import("./middleware");

const ORIGIN = "http://localhost:3000";
const COMPANY = "seguros-teste";
const OTHER = "outra-empresa";
const FORWARDED = "x-middleware-request-x-studio-company";

function visit(
  path: string,
  session: { role: string; company: string } = {
    role: "editor",
    company: COMPANY,
  },
  choice?: string,
): Promise<NextResponse> {
  verifyAccessToken.mockResolvedValue(session);
  const chosen = choice ? [`studio_company=${choice}`] : [];
  const cookie = ["access_token=t", ...chosen].join("; ");
  return middleware(
    new NextRequest(`${ORIGIN}${path}`, { headers: { cookie } }),
  );
}

beforeEach(() => {
  vi.stubEnv("BUSINESS_PROFILE_KEY", "");
  vi.stubEnv("BUSINESS_PROFILE_TENANTS", `${COMPANY},${OTHER}`);
});
afterEach(() => vi.unstubAllEnvs());

describe("a company's own user in the middleware", () => {
  // Scenario: A company's user opens the studio
  it.each([undefined, OTHER, "pedro"])(
    "works as their company when the browser holds %s",
    async (choice) => {
      const response = await visit("/dashboard/create", undefined, choice);
      expect(response.headers.get("location")).toBeNull();
      expect(response.headers.get(FORWARDED)).toBe(COMPANY);
    },
  );

  // Scenario: The owner's pages
  it.each([
    "/dashboard",
    "/dashboard/chat",
    "/dashboard/queue",
    "/dashboard/analytics",
    "/dashboard/personas",
    "/login",
  ])("leads %s to the create screen", async (path) => {
    const response = await visit(path);
    expect(response.headers.get("location")).toBe(`${ORIGIN}/dashboard/create`);
  });

  it("refuses the user list", async () => {
    const response = await visit("/admin/users");
    expect(response.headers.get("location")).toBe(`${ORIGIN}/403`);
  });

  // Scenario: The company is no longer served
  it.each(["/dashboard", "/dashboard/create", "/admin/users"])(
    "refuses %s when the company is not served",
    async (path) => {
      vi.stubEnv("BUSINESS_PROFILE_TENANTS", "");
      const response = await visit(path);
      expect(response.headers.get("location")).toBe(`${ORIGIN}/403`);
      expect(response.headers.get(FORWARDED)).toBeNull();
    },
  );

  it("still opens the login page when the company is not served", async () => {
    vi.stubEnv("BUSINESS_PROFILE_TENANTS", OTHER);
    const response = await visit("/login");
    expect(response.headers.get("location")).toBeNull();
    expect(response.headers.get(FORWARDED)).toBeNull();
  });
});
