/** Gherkin: tests/features/latest-carousels-on-homepage-ae0694.feature */
import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import type { CarouselProjectListResponse } from "@/schemas/carousel";
import { MarketingLatestCarousels } from "./marketing-latest-carousels";
import { loadLatestCarousels } from "./marketing-latest-carousels-data";
import type { Translator } from "./types";

const fetchFeed = vi.hoisted(() => vi.fn());
vi.mock("@/lib/server-fetch", () => ({ fetchPublicCarousels: fetchFeed }));

const { createTranslator } =
  await vi.importActual<typeof import("next-intl")>("next-intl");

type Language = "en" | "pt";
const MESSAGES = { en, pt };
const TITLES = {
  en: ["First EN", "Second EN", en.carousels.untitledCarousel],
  pt: ["Primeiro", "Segundo", pt.carousels.untitledCarousel],
};
const DATE = { en: "Oct 20, 2026", pt: "20/10/2026" };

function project(id: string, title: string, title_en: string): object {
  return {
    id,
    title,
    title_en,
    topic: "",
    language: "pt",
    created_at: "2026-10-20T10:00:00Z",
    design_tokens: {
      images: {
        rendered_slides_pt: [
          `/api/carousels/${id}/preview/images/slide_1.jpg?lang=pt`,
        ],
        rendered_slides_en: [
          `/api/carousels/${id}/preview/images/slide_1.jpg?lang=en`,
        ],
      },
    },
  };
}

function feed(items: object[]): CarouselProjectListResponse {
  return {
    items,
    total: items.length,
    limit: 3,
    offset: 0,
  } as unknown as CarouselProjectListResponse;
}

async function show(locale: Language): Promise<void> {
  const messages = MESSAGES[locale];
  const translator = (namespace: "home" | "carousels"): Translator =>
    createTranslator({ locale, messages, namespace }) as unknown as Translator;
  render(
    <MarketingLatestCarousels
      t={translator("home")}
      tc={translator("carousels")}
      locale={locale}
      carousels={await loadLatestCarousels(
        locale,
        messages.carousels.untitledCarousel,
      )}
    />,
  );
}

beforeEach(() => {
  fetchFeed.mockReset();
});

describe.each(["en", "pt"] as const)("the latest carousels in %s", (locale) => {
  const { home, carousels } = MESSAGES[locale];

  // Scenario: The three latest carousels
  it("shows the feed's cards in order", async () => {
    fetchFeed.mockResolvedValue(
      feed([
        project("c1", "Primeiro", "First EN"),
        project("c2", "Segundo", "Second EN"),
        project("c3", "", ""),
      ]),
    );
    await show(locale);

    expect(
      screen.getByRole("heading", { level: 2, name: home.carousels.title }),
    ).toBeInTheDocument();
    const cards = screen.getAllByRole("listitem");
    expect(cards).toHaveLength(3);
    for (const [index, card] of cards.entries()) {
      const id = `c${index + 1}`;
      const title = TITLES[locale][index] ?? "missing";
      const inside = within(card);
      expect(
        inside.getByRole("heading", { level: 3, name: title }),
      ).toBeInTheDocument();
      expect(inside.getByText(DATE[locale])).toHaveAttribute(
        "datetime",
        "2026-10-20T10:00:00Z",
      );
      expect(
        inside.getByRole("link", {
          name: carousels.openCarousel.replace("{title}", title),
        }),
      ).toHaveAttribute("href", `/carousels/${id}`);
      const cover = inside.getByRole("img");
      expect(cover.getAttribute("src")).toContain(
        `/api/carousels/${id}/images/slide_1.jpg?lang=${locale}`,
      );
      expect(cover).toHaveAttribute("loading", "lazy");
      expect(inside.queryByText("PT")).toBeNull();
    }
    expect(
      screen.getByRole("link", { name: home.carousels.seeAll }),
    ).toHaveAttribute("href", "/carousels");
  });
});

it("shows a carousel without a cover, with its title and link", async () => {
  fetchFeed.mockResolvedValue(
    feed([{ ...project("c1", "Primeiro", "First EN"), design_tokens: null }]),
  );
  await show("en");
  const card = within(screen.getByRole("listitem"));
  expect(card.queryByRole("img")).toBeNull();
  expect(card.getByRole("heading", { name: "First EN" })).toBeInTheDocument();
  expect(card.getByRole("link")).toHaveAttribute("href", "/carousels/c1");
});

// Scenario: The three latest carousels
// Scenario: The feed is empty, slow or down
it("asks the feed of the carousels page for three, with the time limit", async () => {
  fetchFeed.mockResolvedValue(feed([]));
  await loadLatestCarousels("en", "Untitled");
  expect(fetchFeed).toHaveBeenCalledWith(3, 0, {
    cache: "no-store",
    timeoutMs: 2000,
  });
});

// Scenario: The feed is empty, slow or down
it("shows nothing without carousels", async () => {
  fetchFeed.mockResolvedValue(feed([]));
  await show("en");
  expect(document.body.textContent).toBe("");
});
