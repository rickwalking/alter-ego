/** Gherkin: tests/features/studio-per-deployment-ae0657.feature */
import { afterEach, describe, expect, it, vi } from "vitest";
import RootLayout from "./layout";
import { dynamic } from "./robots";

vi.mock("react/compiler-runtime", () => ({
  c: (size: number) =>
    Array.from({ length: size }, () => Symbol.for("react.memo_cache_sentinel")),
}));
vi.mock("next/font/google", () => ({ Inter: () => ({ variable: "inter" }) }));
vi.mock("next-intl/server", () => ({
  getMessages: () => Promise.resolve({}),
}));
vi.mock("@/i18n/request-locale", () => ({
  getRequestLocale: () => Promise.resolve("pt"),
}));

interface HtmlProps {
  className?: string;
  "data-theme"?: string;
}

async function htmlProps(key: string): Promise<HtmlProps> {
  vi.stubEnv("BUSINESS_PROFILE_KEY", key);
  const html = (await RootLayout({
    children: null,
  })) as React.ReactElement<HtmlProps>;
  return html.props;
}

afterEach(() => vi.unstubAllEnvs());

describe("the theme of the page", () => {
  // Scenario: A company deployment shows no personal identity
  it("is the neutral light one on a company deployment", async () => {
    const props = await htmlProps("seguros-de-vida");
    expect(props["data-theme"]).toBe("neutral");
    expect(props.className).toBeUndefined();
  });

  // Scenario: Personal deployment looks the same
  it("is the dark one on the personal deployment", async () => {
    const props = await htmlProps("pedro");
    expect(props["data-theme"]).toBeUndefined();
    expect(props.className).toBe("dark");
  });
});

describe("robots.txt", () => {
  // Scenario: The personal site is off on a company deployment
  it("is read per request, when the deployment is known", () => {
    expect(dynamic).toBe("force-dynamic");
  });
});
