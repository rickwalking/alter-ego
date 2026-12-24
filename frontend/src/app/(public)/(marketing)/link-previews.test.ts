/** Gherkin: tests/features/link-previews-ae0675.feature */
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Metadata } from "next";
import { describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { generateMetadata as book } from "./book/page";
import { generateMetadata as home } from "./page";
import { generateMetadata as partners } from "./partners/page";
import { generateMetadata as privacidade } from "./privacidade/page";
import { generateMetadata as privacy } from "./privacy/page";

const SITE = "https://marinssolutions.com";
const WIDTH_OFFSET = 16;
const HEIGHT_OFFSET = 20;
const visitor = vi.hoisted((): { locale: "en" | "pt" } => ({ locale: "en" }));

vi.mock("@/i18n/request-locale", () => ({
  getRequestLocale: () => Promise.resolve(visitor.locale),
}));
vi.mock("next-intl/server", async () => {
  const { createTranslator } =
    await vi.importActual<typeof import("next-intl")>("next-intl");
  interface Request {
    locale: "en" | "pt";
    namespace: "home";
  }
  return {
    getTranslations: (request: "home" | Request) => {
      const { locale, namespace } =
        typeof request === "string"
          ? { locale: visitor.locale, namespace: request }
          : request;
      const messages = locale === "pt" ? pt : en;
      return Promise.resolve(createTranslator({ locale, messages, namespace }));
    },
  };
});

const HEADLINE = {
  en: "I build AI into your product · Pedro Marins",
  pt: "Eu coloco IA no seu produto · Pedro Marins",
};
const OG_LOCALE = { en: "en_US", pt: "pt_BR" };

const PAGES = [
  {
    generate: home,
    reader: "en",
    language: "en",
    address: SITE,
    title: HEADLINE.en,
    description: en.home.hero.subtitle,
  },
  {
    generate: home,
    reader: "pt",
    language: "pt",
    address: SITE,
    title: HEADLINE.pt,
    description: pt.home.hero.subtitle,
  },
  {
    generate: partners,
    reader: "en",
    language: "en",
    address: `${SITE}/partners`,
    title: "AI engineering for agencies · Pedro Marins",
    description: en.partners.intro,
  },
  {
    generate: partners,
    reader: "pt",
    language: "pt",
    address: `${SITE}/partners`,
    title: "Engenharia de IA para agências · Pedro Marins",
    description: pt.partners.intro,
  },
  {
    generate: book,
    reader: "en",
    language: "en",
    address: `${SITE}/book`,
    title: "Book a call · Pedro Marins",
    description: en.booking.intro,
  },
  {
    generate: book,
    reader: "pt",
    language: "pt",
    address: `${SITE}/book`,
    title: "Agendar uma conversa · Pedro Marins",
    description: pt.booking.intro,
  },
  {
    generate: privacy,
    reader: "pt",
    language: "en",
    address: `${SITE}/privacy`,
    title: "Privacy Policy · Pedro Marins",
    description: en.privacy.data.closing,
  },
  {
    generate: privacidade,
    reader: "en",
    language: "pt",
    address: `${SITE}/privacidade`,
    title: "Política de Privacidade · Pedro Marins",
    description: pt.privacy.data.closing,
  },
] as const;

describe.each(PAGES)(
  "$address in $language for a $reader reader",
  ({ generate, reader, language, address, title, description }) => {
    function read(): Promise<Metadata> {
      visitor.locale = reader;
      return generate();
    }

    // Scenario: Shared page
    // Scenario: The policies keep their own language
    it("has its own title, description and image", async () => {
      const metadata = await read();
      const images = [
        {
          url: `${SITE}/link-preview-${language}.png`,
          width: 1200,
          height: 630,
          alt: HEADLINE[language],
        },
      ];
      expect(metadata).toMatchObject({ title, description });
      expect(metadata.openGraph).toEqual({
        title,
        description,
        type: "website",
        locale: OG_LOCALE[language],
        images,
      });
      expect(metadata.twitter).toEqual({
        card: "summary_large_image",
        title,
        description,
        images,
      });
    });

    // Scenario: Canonical URL
    it("has one address", async () => {
      expect((await read()).alternates?.canonical).toBe(address);
    });

    // Scenario: No page is presented as a chatbot
    it("is not presented as a chatbot", () => {
      expect(`${title} ${description}`).not.toMatch(
        /chat|assistant|assistente|everything|sabe tudo|alter.?ego/i,
      );
    });
  },
);

// Scenario: Shared page
it.each([en, pt])("uses the homepage's headline as its title", (messages) => {
  const { titleLine1, titleHighlight } = messages.home.hero;
  expect(messages.pageTitles.home).toBe(`${titleLine1} ${titleHighlight}`);
});

// Scenario: Shared page
it.each(["en", "pt"])("has a %s image of 1200 by 630 pixels", (language) => {
  const png = readFileSync(
    join(process.cwd(), "public", `link-preview-${language}.png`),
  );
  expect(png.readUInt32BE(WIDTH_OFFSET)).toBe(1200);
  expect(png.readUInt32BE(HEIGHT_OFFSET)).toBe(630);
});
