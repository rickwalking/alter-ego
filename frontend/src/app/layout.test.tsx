/**
 * Gherkin: tests/features/studio-per-deployment-ae0657.feature,
 * tests/features/site-icon-ae0690.feature,
 * tests/features/link-previews-ae0675.feature,
 * tests/features/blog-link-preview-ae0746.feature,
 * tests/features/company-dark-mode-ae0800.feature
 */
import { existsSync } from "node:fs";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { SITE_URL } from "@/constants/api";
import RootLayout, { generateMetadata } from "./layout";
import { dynamic } from "./robots";

vi.mock("react/compiler-runtime", () => ({
  c: (size: number) =>
    Array.from({ length: size }, () => Symbol.for("react.memo_cache_sentinel")),
}));
vi.mock("next/font/google", () => ({ Inter: () => ({ variable: "inter" }) }));
vi.mock("next-intl/server", () => ({
  getMessages: () => Promise.resolve({}),
  getTranslations: () => Promise.resolve((key: string) => key),
}));
vi.mock("@/i18n/request-locale", () => ({
  getRequestLocale: () => Promise.resolve("pt"),
}));

const chosen = vi.hoisted(() => ({ cookie: undefined as string | undefined }));
vi.mock("next/headers", async (importOriginal) => ({
  ...(await importOriginal<typeof import("next/headers")>()),
  headers: () => Promise.resolve(new Headers()),
  cookies: () =>
    Promise.resolve({
      get: (name: string) =>
        name === "appearance" && chosen.cookie
          ? { value: chosen.cookie }
          : undefined,
    }),
}));

interface HtmlProps {
  className?: string;
  "data-appearance"?: string;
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

describe("the appearance of the page", () => {
  afterEach(() => {
    chosen.cookie = undefined;
  });

  // Scenario: The choice is remembered
  it.each(["light", "dark", "system"])(
    "is %s from the first moment when that was chosen",
    async (choice) => {
      chosen.cookie = choice;
      const props = await htmlProps("seguros-de-vida");
      expect(props["data-appearance"]).toBe(choice);
    },
  );

  // Scenario: A studio looks as before until somebody chooses
  it.each([undefined, "purple"])(
    "is light when the cookie is %s",
    async (value) => {
      chosen.cookie = value;
      const props = await htmlProps("seguros-de-vida");
      expect(props["data-appearance"]).toBe("light");
    },
  );

  // Scenario: The personal studio stays as it is
  it("is not set on the personal deployment", async () => {
    chosen.cookie = "light";
    const props = await htmlProps("pedro");
    expect(props["data-appearance"]).toBeUndefined();
    expect(props.className).toBe("dark");
  });
});

describe("the icon of the page", () => {
  async function iconPaths(key: string): Promise<string[]> {
    vi.stubEnv("BUSINESS_PROFILE_KEY", key);
    const { icons } = await generateMetadata();
    return JSON.stringify(icons).match(/\/[\w-]+\.(?:ico|svg|png)/g) ?? [];
  }

  // Scenario: The personal site shows its own icon
  it("is the site's mark on the personal deployment", async () => {
    const paths = await iconPaths("pedro");
    expect(paths).toEqual([
      "/favicon.ico",
      "/icon.svg",
      "/apple-touch-icon.png",
    ]);
    for (const path of paths) {
      expect(existsSync(join(process.cwd(), "public", path))).toBe(true);
    }
  });

  // Scenario: A company never shows the personal icon
  it("is the neutral one on a company deployment", async () => {
    expect(await iconPaths("seguros-de-vida")).toEqual(["/company-icon.svg"]);
  });
});

describe("the description of a page without its own", () => {
  // Scenario: No page is presented as a chatbot
  it("is the homepage's on the personal deployment", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "pedro");
    const { title, description, openGraph } = await generateMetadata();
    expect(description).toBe("hero.subtitle");
    expect(openGraph).toEqual({ title, description, type: "website" });
  });

  // Scenario: A company deployment shows no personal identity
  it("is the company's on a company deployment", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "seguros-de-vida");
    const { description, openGraph } = await generateMetadata();
    expect(description).toBe("tagline");
    expect(openGraph).toBeUndefined();
  });
});

describe("the address of a shared picture", () => {
  // Scenario: The picture of a shared link has the public address
  it("starts with the public site", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "pedro");
    const { metadataBase } = await generateMetadata();
    const picture = new URL(
      "/api/blog-images/post/cover.jpg",
      metadataBase ?? "",
    );
    expect(picture.href).toBe(`${SITE_URL}/api/blog-images/post/cover.jpg`);
    expect(picture.hostname).not.toBe("localhost");
  });
});

describe("robots.txt", () => {
  // Scenario: The personal site is off on a company deployment
  it("is read per request, when the deployment is known", () => {
    expect(dynamic).toBe("force-dynamic");
  });
});
