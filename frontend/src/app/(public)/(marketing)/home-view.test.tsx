/**
 * Gherkin: tests/features/launch-homepage-ae0674.feature,
 * tests/features/latest-carousels-on-homepage-ae0694.feature
 */
import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import type { PublicCarouselCard } from "@/lib/public-carousels";
import type { NeonBlogPostCardProps } from "@/schemas/neon-blog-post-card";
import { HomeView, loadHome } from "./home-view";

const visitor = vi.hoisted((): { locale: "en" | "pt" } => ({ locale: "en" }));
const MESSAGES = { en, pt };
const POST: NeonBlogPostCardProps = {
  id: "p1",
  title: "A published post",
  href: "/blog/p1",
  createdAt: "2026-10-20T00:00:00Z",
};
const CAROUSEL: PublicCarouselCard = {
  id: "c1",
  title: "A published carousel",
  coverUrl: null,
  createdAt: "2026-10-20T00:00:00Z",
  language: "pt",
  slideCount: 7,
  href: "/carousels/c1",
};
const PRICES = {
  en: ["$1,500", "$5,000", "$3,000"],
  pt: ["R$ 2.500", "R$ 8.000", "R$ 5.000"],
};

vi.mock("@/i18n/request-locale", () => ({
  getRequestLocale: () => Promise.resolve(visitor.locale),
}));
vi.mock("next-intl/server", async () => {
  const { createTranslator } =
    await vi.importActual<typeof import("next-intl")>("next-intl");
  return {
    getTranslations: (namespace: "home") =>
      Promise.resolve(
        createTranslator({
          locale: visitor.locale,
          messages: visitor.locale === "pt" ? pt : en,
          namespace,
        }),
      ),
  };
});
vi.mock("./marketing-latest-carousels-data", () => ({
  loadLatestCarousels: () => Promise.resolve([CAROUSEL]),
}));
vi.mock("./marketing-latest-posts-data", () => ({
  loadLatestPostCards: () => Promise.resolve([POST]),
}));

function section(name: string): HTMLElement {
  const found = screen
    .getByRole("heading", { level: 2, name })
    .closest("section");
  if (!found) throw new Error(`no section named ${name}`);
  return found;
}

async function open(locale: "en" | "pt"): Promise<HTMLElement> {
  visitor.locale = locale;
  return render(<HomeView {...await loadHome()} />).container;
}

beforeEach(() => {
  visitor.locale = "en";
});

describe.each(["en", "pt"] as const)("the homepage in %s", (locale) => {
  const { home, services } = MESSAGES[locale];

  // Scenario: The sections follow one order
  // Scenario: The three latest carousels
  it("shows the sections in order", async () => {
    await open(locale);
    expect(
      screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent),
    ).toEqual([
      home.offers.title,
      home.capabilities.title,
      home.technologies.title,
      home.work.title,
      home.carousels.title,
      home.posts.title,
      home.about.title,
      home.closing.title,
    ]);
  });

  // Scenario: The homepage opens with what I do
  it("shows the badge, the headline and the two buttons", async () => {
    await open(locale);
    expect(screen.getByText(home.hero.badge)).toBeInTheDocument();
    const [book, offers] = within(
      screen.getByTestId("hero-actions"),
    ).getAllByRole("link");
    expect(book).toHaveTextContent(home.bookCall);
    expect(book).toHaveAttribute("href", "/book");
    expect(offers).toHaveTextContent(home.hero.services);
    expect(offers).toHaveAttribute("href", "/#services");
  });

  // Scenario: From an offer to booking
  // Scenario: One currency for each language
  it("offers three services with their price and booking link", async () => {
    await open(locale);
    const offers = section(home.offers.title);
    expect(offers).toHaveAttribute("id", "services");
    const cards = within(offers).getAllByRole("listitem");
    expect(cards).toHaveLength(3);
    for (const [index, id] of (
      ["assessment", "sprint", "fractional"] as const
    ).entries()) {
      const { name, summary } = services.items[id];
      const card = cards[index];
      expect(card).toHaveTextContent(name);
      expect(card).toHaveTextContent(summary);
      expect(card).toHaveTextContent(PRICES[locale][index] ?? "missing");
      expect(
        screen.getByRole("link", { name: `${home.bookCall} ${name}` }),
      ).toHaveAttribute("href", `/book?service=${id}`);
    }
    expect(offers.textContent.includes("R$")).toBe(locale === "pt");
  });

  // Scenario: An agency finds its page
  it("leads agencies to their page", async () => {
    await open(locale);
    const { title, description } = home.offers.agencies;
    const card = screen.getByTestId("agencies-card");
    expect(card).toHaveAttribute("href", "/partners");
    expect(card).toHaveTextContent(`${title}${description}`);
  });

  it("lists what I can build and the technologies", async () => {
    await open(locale);
    const built = within(section(home.capabilities.title))
      .getAllByRole("listitem")
      .map((item) => item.textContent);
    expect(built).toEqual(
      Object.values(home.capabilities.items).map(
        ({ name, text }) => `${name}${text}`,
      ),
    );
    const groups = within(section(home.technologies.title))
      .getAllByRole("heading", { level: 3 })
      .map((heading) => [
        heading.textContent,
        within(heading.parentElement!)
          .getAllByRole("listitem")
          .map((item) => item.textContent),
      ]);
    const { ai, backend, frontend, cloud } = home.technologies.groups;
    expect(groups).toEqual([
      [
        ai,
        [
          "LangGraph",
          "LangChain",
          "RAG",
          "OpenSearch",
          "pgvector",
          "Pinecone",
          "Langfuse",
        ],
      ],
      [backend, ["Python", "FastAPI", "Node.js", "PostgreSQL", "Redis"]],
      [frontend, ["TypeScript", "React", "Next.js", "Angular"]],
      [cloud, ["AWS", "Kubernetes", "Docker", "Terraform"]],
    ]);
  });

  // Scenario: My own projects
  it("shows my projects with a way to open each", async () => {
    await open(locale);
    const work = section(home.work.title);
    expect(work).toHaveAttribute("id", "work");
    for (const { name, text } of Object.values(home.work.items)) {
      expect(work).toHaveTextContent(name);
      expect(work).toHaveTextContent(text);
    }
    expect(
      screen.getByRole("link", { name: home.work.tryAlterEgo }),
    ).toHaveAttribute("href", "/chat");
    for (const [id, repository] of [
      ["benchmark", "llm-benchmark"],
      ["reels", "telegram-reels-pipeline"],
      ["carona", "carona-solidaria"],
    ] as const) {
      const link = screen.getByRole("link", {
        name: `${home.work.repository} ${home.work.items[id].name}`,
      });
      expect(link).toHaveAttribute(
        "href",
        `https://github.com/rickwalking/${repository}`,
      );
      expect(link).toHaveAttribute("target", "_blank");
      expect(link).toHaveAttribute("rel", "noopener noreferrer");
    }
  });

  it("closes with about me and a call to book", async () => {
    await open(locale);
    const about = section(home.about.title);
    expect(about).toHaveAttribute("id", "about");
    for (const text of [
      home.about.intro,
      home.about.career,
      home.about.direct,
    ]) {
      expect(within(about).getByText(text)).toBeInTheDocument();
    }
    const closing = within(section(home.closing.title));
    expect(closing.getByText(home.closing.text)).toBeInTheDocument();
    expect(closing.getByRole("link", { name: home.bookCall })).toHaveAttribute(
      "href",
      "/book",
    );
  });

  // Scenario: The workflow is one description
  it("describes the workflow once and hides its frames", async () => {
    await open(locale);
    const workflow = screen.getByRole("figure", { name: home.workflow.label });
    const steps = Object.values(home.workflow.scenarios).flatMap((scenario) =>
      Object.values(scenario),
    );
    expect(steps).toHaveLength(12);
    const description = within(workflow).getByTestId("workflow-description");
    const frames = within(workflow).getByTestId("workflow-frames");
    expect(frames).toHaveAttribute("aria-hidden", "true");
    for (const step of steps) {
      expect(description).toHaveTextContent(step);
      expect(within(frames).getByText(step)).toBeInTheDocument();
    }
    expect(
      within(workflow).getByRole("checkbox", { name: home.workflow.pause }),
    ).not.toBeChecked();
  });
});
