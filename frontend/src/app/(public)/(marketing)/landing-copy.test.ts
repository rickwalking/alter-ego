import { describe, expect, it } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";

type TranslationNode = string | { [key: string]: TranslationNode };

function leafKeys(node: TranslationNode, prefix = ""): string[] {
  if (typeof node === "string") return [prefix];
  return Object.entries(node).flatMap(([key, value]) =>
    leafKeys(value, prefix ? `${prefix}.${key}` : key),
  );
}

function sortedKeys(node: TranslationNode): string[] {
  return leafKeys(node).sort((a, b) => a.localeCompare(b));
}

// Scenario: Landing copy is complete and in sync in both locales
describe("landing copy", () => {
  it("has the same landing keys in pt and en", () => {
    expect(sortedKeys(pt.home)).toEqual(sortedKeys(en.home));
    expect(sortedKeys(pt.common.nav)).toEqual(sortedKeys(en.common.nav));
  });

  it("has no version badge, no counts and no list of site features", () => {
    for (const home of [en.home, pt.home]) {
      expect(leafKeys(home)).not.toContain("hero.badgeVersion");
      expect(Object.keys(home)).not.toContain("stats");
      expect(Object.keys(home)).not.toContain("features");
      expect(Object.keys(home)).not.toContain("terminal");
    }
  });

  // Scenario: The homepage opens with what I do
  it("opens with the approved headline and buttons", () => {
    expect(en.home).toMatchObject({
      bookCall: "Book a call",
      hero: {
        badge: "AI Engineering",
        titleLine1: "I build AI into",
        titleHighlight: "your product",
        subtitle:
          "I'm Pedro Marins, an AI engineer in Rio de Janeiro. I review AI ideas, build prototypes and work part-time with teams and agencies.",
        services: "See the services",
      },
    });
    expect(pt.home).toMatchObject({
      bookCall: "Agendar uma conversa",
      hero: {
        badge: "Engenharia de IA",
        titleLine1: "Eu coloco IA no",
        titleHighlight: "seu produto",
        subtitle:
          "Sou Pedro Marins, engenheiro de IA no Rio de Janeiro. Avalio ideias de IA, desenvolvo protótipos e trabalho em tempo parcial com times e agências.",
        services: "Ver os serviços",
      },
    });
  });

  // Scenario: An agency finds its page
  it("describes the card for agencies with the approved text", () => {
    expect(en.home.offers.agencies).toEqual({
      title: "For Agencies",
      description:
        "You keep the client. I build the AI part of the project as part of your team, under your brand.",
    });
    expect(pt.home.offers.agencies).toEqual({
      title: "Para Agências",
      description:
        "O cliente continua sendo seu. Eu desenvolvo a parte de IA do projeto como parte do seu time, com a sua marca.",
    });
  });

  // Scenario: My own projects
  it("says one run for each model and names no winner", () => {
    expect(en.home.work.items.benchmark.text).toContain("One run per model");
    expect(pt.home.work.items.benchmark.text).toContain(
      "Uma execução por modelo",
    );
    for (const { text } of [
      en.home.work.items.benchmark,
      pt.home.work.items.benchmark,
    ]) {
      expect(text).not.toMatch(
        /\bwin|won|best|melhor|venc|claude|gpt|gemini|glm|deepseek|qwen|kimi/i,
      );
    }
  });

  // Scenario: Landing copy makes no overclaim
  it("does not claim the assistant knows everything", () => {
    expect(JSON.stringify(pt.home)).not.toMatch(/sabe tudo/i);
    expect(JSON.stringify(en.home)).not.toMatch(/knows everything/i);
  });

  // Scenario: Landing copy makes no overclaim
  it("describes the latest-posts feed as carousels, not blog posts", () => {
    expect(pt.home.posts.subtitle).toMatch(/Carrosséis/i);
    expect(pt.home.posts.subtitle).not.toMatch(/posts de blog/i);
    expect(en.home.posts.subtitle).toMatch(/carousels/i);
    expect(en.home.posts.subtitle).not.toMatch(/blog posts/i);
  });
});
