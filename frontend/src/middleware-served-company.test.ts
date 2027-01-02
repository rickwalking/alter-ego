/** Gherkin: tests/features/dashboard-companies-ae0685.feature */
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
const FORWARDED = "x-middleware-request-x-studio-company";

function visit(
  path: string,
  role: string | null,
  company: string | null = COMPANY,
): Promise<NextResponse> {
  verifyAccessToken.mockResolvedValue(role ? { role } : null);
  const cookies = [
    ...(role ? ["access_token=t"] : []),
    ...(company === null ? [] : [`studio_company=${company}`]),
  ];
  return middleware(
    new NextRequest(`${ORIGIN}${path}`, {
      headers: { cookie: cookies.join("; ") },
    }),
  );
}

/** Whether the answer removes the choice from the browser. */
function removesChoice(response: NextResponse): boolean {
  return response.cookies.get("studio_company")?.maxAge === 0;
}

beforeEach(() => {
  vi.stubEnv("BUSINESS_PROFILE_KEY", "");
  vi.stubEnv("BUSINESS_PROFILE_TENANTS", COMPANY);
});
afterEach(() => vi.unstubAllEnvs());

describe("a chosen company in the middleware", () => {
  // Scenario: Choosing a company
  it.each([
    "/dashboard/create",
    "/dashboard/create/0f8fad5b-d9cb-469f-a165-70867728950e/publish",
    "/dashboard/workflow",
    "/dashboard/rubrics",
    "/dashboard/knowledge",
    "/dashboard/instagram",
    "/dashboard/account/password",
  ])("hands the checked choice to %s", async (path) => {
    const response = await visit(path, "admin");
    expect(response.headers.get("location")).toBeNull();
    expect(response.headers.get(FORWARDED)).toBe(COMPANY);
  });

  // Scenario: The pages of a company
  it.each([
    "/dashboard",
    "/dashboard/chat",
    "/dashboard/blog-posts",
    "/dashboard/calendar",
    "/dashboard/personas",
    "/dashboard/palettes",
    "/dashboard/queue",
    "/dashboard/analytics",
    "/dashboard/workflow-other",
    "/admin/users",
  ])("leads %s to the create screen", async (path) => {
    const response = await visit(path, "admin");
    expect(response.headers.get("location")).toBe(`${ORIGIN}/dashboard/create`);
  });

  // Scenario: Only an administrator can choose
  it("removes an editor's choice and serves the personal page", async () => {
    const response = await visit("/dashboard/create", "editor");
    expect(response.headers.get("location")).toBeNull();
    expect(response.headers.get(FORWARDED)).toBeNull();
    expect(removesChoice(response)).toBe(true);
  });

  // Scenario: A choice that is not served
  it.each(["seguros-de-vida", "pedro", ""])(
    "removes the choice %j, which is not served",
    async (company) => {
      const response = await visit("/dashboard", "admin", company);
      expect(response.headers.get("location")).toBeNull();
      expect(response.headers.get(FORWARDED)).toBeNull();
      expect(removesChoice(response)).toBe(true);
    },
  );

  // Scenario: The public site
  it("keeps the public site personal", async () => {
    const response = await visit("/blog", "admin");
    expect(response.headers.get("location")).toBeNull();
    expect(response.headers.get(FORWARDED)).toBeNull();
  });

  it("asks for a login without a session", async () => {
    const response = await visit("/dashboard/create", null);
    expect(response.headers.get("location")).toContain("/login");
    expect(response.headers.get(FORWARDED)).toBeNull();
  });

  // Scenario: No companies listed
  it.each(["", " , "])(
    "opens the owner's page and forgets a company that is not served: %j",
    async (listed) => {
      vi.stubEnv("BUSINESS_PROFILE_TENANTS", listed);
      const response = await visit("/dashboard/queue", "admin");
      expect(response.headers.get("location")).toBeNull();
      expect(response.headers.get(FORWARDED)).toBeNull();
      expect(removesChoice(response)).toBe(true);
    },
  );

  it("ignores a list on a company deployment", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "seguros-de-vida");
    const response = await visit("/dashboard/queue", "admin");
    expect(response.headers.get("location")).toBeNull();
    expect(response.headers.get(FORWARDED)).toBeNull();
  });
});
