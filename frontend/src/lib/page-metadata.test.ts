import { afterEach, describe, expect, it, vi } from "vitest";

const locale = vi.hoisted(() => ({ value: "en" }));
vi.mock("next-intl/server", async () => {
  const en = (await import("@/i18n/locales/en.json")).default;
  const pt = (await import("@/i18n/locales/pt.json")).default;
  return {
    getTranslations: (namespace: string) => {
      const messages = locale.value === "pt" ? pt : en;
      const byNamespace: Record<string, Record<string, unknown>> = {
        pageTitles: messages.pageTitles,
        blog: messages.blog,
        home: { "hero.subtitle": messages.home.hero.subtitle },
      };
      return Promise.resolve((key: string) => {
        const value = byNamespace[namespace]?.[key];
        return typeof value === "string" ? value : key;
      });
    },
  };
});

import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { pageMetadata } from "./page-metadata";

afterEach(() => vi.unstubAllEnvs());

describe("pageMetadata", () => {
  // Scenario: Dashboard pages have their own titles
  it("names the page and the site in the title and og:title", async () => {
    locale.value = "en";
    const metadata = await pageMetadata("calendar");
    expect(metadata.title).toBe("Calendar · Pedro Marins");
    expect(metadata.openGraph?.title).toBe("Calendar · Pedro Marins");
  });

  // Scenario: Titles follow the interface language
  it("uses the interface language", async () => {
    locale.value = "pt";
    expect((await pageMetadata("calendar")).title).toBe(
      "Calendário · Pedro Marins",
    );
    locale.value = "en";
  });

  // Scenario: A page without its own description keeps the site og:description
  it.each([["login"], ["forbidden"], ["notFound"], ["dashboard"]] as const)(
    "gives %s og:type and the site og:description",
    async (key) => {
      locale.value = "en";
      const metadata = await pageMetadata(key);
      expect(metadata.openGraph).toEqual({
        title: metadata.title,
        description: en.home.hero.subtitle,
        type: "website",
      });
      expect(metadata.description).toBeUndefined();
    },
  );

  // Scenario: A company deployment shows no personal identity
  it("gives a company page the company's description", async () => {
    vi.stubEnv("BUSINESS_PROFILE_KEY", "seguros-de-vida");
    expect((await pageMetadata("login")).openGraph?.description).toBe(
      "tagline",
    );
  });

  // Scenario: A page without its own description keeps the site og:description
  it("describes the site in the interface language", async () => {
    locale.value = "pt";
    expect((await pageMetadata("login")).openGraph?.description).toBe(
      pt.home.hero.subtitle,
    );
    locale.value = "en";
  });
});
