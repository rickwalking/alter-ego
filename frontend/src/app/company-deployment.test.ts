/**
 * Gherkin: tests/features/studio-per-deployment-ae0657.feature,
 * tests/features/link-previews-ae0675.feature
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import robots from "@/app/robots";
import { middleware } from "@/middleware";
import { isPersonalDeployment } from "@/lib/deployment";

const ORIGIN = "http://localhost:3000";
const COMPANY = "seguros-de-vida";

function visit(path: string): Promise<Response> {
  return middleware(new NextRequest(`${ORIGIN}${path}`));
}

afterEach(() => vi.unstubAllEnvs());

describe("the deployment's profile", () => {
  // Scenario: Personal deployment looks the same
  it.each(["", "  ", "pedro", " pedro "])("is personal for %j", (key) => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", key);
    expect(isPersonalDeployment()).toBe(true);
  });

  // Scenario: Insurance deployment
  it("is a company's for any other key", () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", COMPANY);
    expect(isPersonalDeployment()).toBe(false);
  });
});

describe("routes of a company deployment", () => {
  // Scenario: The personal site is off on a company deployment
  it.each([
    "/",
    "/blog",
    "/blog/some-post",
    "/carousels/1",
    "/chat",
    "/privacidade",
    "/dashboard/chat",
    "/dashboard/blog-posts/1/edit",
  ])("sends %s to the create screen", async (path) => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", COMPANY);
    const response = await visit(path);
    expect(response.headers.get("location")).toBe(`${ORIGIN}/dashboard/create`);
  });

  // Scenario: The personal site is off on a company deployment
  // Scenario: Company deployment
  it.each([
    "/about-pedro.jpg",
    "/sitemap.xml",
    "/link-preview-en.png",
    "/carousel-spacex/index.html",
    "/carousel-spacex/slide_1.jpg",
  ])("does not find %s", async (path) => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", COMPANY);
    expect((await visit(path)).status).toBe(404);
  });

  it("still guards the studio and serves the login page", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", COMPANY);
    const guarded = await visit("/dashboard/create");
    expect(guarded.headers.get("location")).toContain("/login?redirect=");
    expect((await visit("/login")).headers.get("location")).toBeNull();
    const mark = await visit("/business-profiles/seguros-de-vida/slide_1.webp");
    expect(mark.status).toBe(200);
  });

  // Scenario: Personal deployment looks the same
  it.each(["/", "/blog", "/chat", "/about-pedro.jpg", "/sitemap.xml"])(
    "serves %s on the personal deployment",
    async (path) => {
      const response = await visit(path);
      expect(response.status).toBe(200);
      expect(response.headers.get("location")).toBeNull();
    },
  );
});

describe("robots.txt", () => {
  // Scenario: The personal site is off on a company deployment
  it("keeps a company deployment out of search engines", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", COMPANY);
    expect(await robots()).toEqual({
      rules: { userAgent: "*", disallow: "/" },
    });
  });

  // Scenario: Personal deployment looks the same
  it("is unchanged on the personal deployment", async () => {
    expect(await robots()).toEqual({
      rules: { userAgent: "*", allow: "/", disallow: "/api/" },
      sitemap: "https://marinssolutions.com/sitemap.xml",
    });
  });
});
