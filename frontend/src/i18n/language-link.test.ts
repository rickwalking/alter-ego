/** Gherkin: tests/features/language-links-ae0672.feature */
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { middleware } from "@/middleware";
import { linkedLocale, withoutLanguageParam } from "./language-link";

const ORIGIN = "http://localhost:3000";
const FORWARDED_COOKIES = "x-middleware-request-cookie";

function open(path: string, cookie = "locale=pt; other=1"): Promise<Response> {
  return middleware(
    new NextRequest(`${ORIGIN}${path}`, { headers: { cookie } }),
  );
}

afterEach(() => vi.unstubAllEnvs());

describe("linkedLocale", () => {
  // Scenario: The link wins over the cookie and the browser
  it.each(["/", "/partners", "/book"])("reads lang on %s", (path) => {
    expect(linkedLocale(new URL(`${ORIGIN}${path}?lang=pt`))).toBe("pt");
  });

  // Scenario: Invalid language
  it.each(["", "?lang=", "?lang=fr", "?lang=EN", "?lang=en-US"])(
    "ignores %j",
    (query) => {
      expect(linkedLocale(new URL(`${ORIGIN}/book${query}`))).toBeNull();
    },
  );

  // Scenario: Content pages keep their own parameter
  it.each(["/blog/1", "/carousels/1", "/blog", "/privacy", "/booking"])(
    "leaves lang alone on %s",
    (path) => {
      const url = new URL(`${ORIGIN}${path}?lang=pt`);
      expect(linkedLocale(url)).toBeNull();
      expect(withoutLanguageParam(url)).toBeNull();
    },
  );
});

describe("withoutLanguageParam", () => {
  // Scenario: Switching language after a shared link
  it("drops lang and keeps the rest", () => {
    const url = new URL(`${ORIGIN}/book?lang=en&service=sprint#next`);
    expect(withoutLanguageParam(url)).toBe("/book?service=sprint#next");
    expect(withoutLanguageParam(new URL(`${ORIGIN}/?lang=xx`))).toBe("/");
    expect(withoutLanguageParam(new URL(`${ORIGIN}/book`))).toBeNull();
  });
});

describe("a page opened with lang", () => {
  // Scenario: The link wins over the cookie and the browser
  // Scenario: The choice is remembered
  it("renders in that language and remembers it", async () => {
    const response = await open("/book?lang=en");
    expect(response.headers.get(FORWARDED_COOKIES)).toBe("locale=en; other=1");
    const saved = response.headers.get("set-cookie") ?? "";
    expect(saved).toMatch(/^locale=en; Path=\/;/);
    expect(saved).toMatch(/Max-Age=31536000/);
    expect(saved).toMatch(/SameSite=lax/i);
    expect(saved).not.toMatch(/HttpOnly/i);
  });

  // Scenario: Invalid language
  // Scenario: Content pages keep their own parameter
  it.each([
    "/book?lang=fr",
    "/book",
    "/blog/1?lang=en",
    "/carousels/1?lang=en",
  ])("changes nothing for %s", async (path) => {
    const response = await open(path);
    expect(response.status).toBe(200);
    expect(response.headers.get("set-cookie")).toBeNull();
    expect(response.headers.get(FORWARDED_COOKIES)).toBeNull();
  });

  // Scenario: Company deployment
  it("is not served on a company deployment", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "seguros-de-vida");
    for (const path of ["/book?lang=en", "/privacy"]) {
      const response = await open(path);
      expect(response.headers.get("location")).toBe(
        `${ORIGIN}/dashboard/create`,
      );
      expect(response.headers.get("set-cookie")).toBeNull();
    }
  });
});
