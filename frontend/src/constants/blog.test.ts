import { describe, it, expect } from "vitest";
import {
  BLOG_CSS_VARS,
  FALLBACK_DESIGN_TOKENS,
  designTokensToCssVars,
} from "@/constants/blog";
import { carouselDesignResponseSchema } from "@/schemas/carousel";

const MOCK_DESIGN = {
  colors: {
    primary: "#ef4444",
    accent: "#00d4ff",
    bg: "#0a0e17",
    text: "#ffffff",
    text_muted: "rgba(255,255,255,0.63)",
    text_dim: "rgba(255,255,255,0.48)",
    border: "#ef444433",
    glow: "#ef44440D",
  },
  typography: {
    font_family_heading: "'Inter', sans-serif",
    font_family_body: "'Inter', sans-serif",
    font_family_badge: "'JetBrains Mono', monospace",
  },
  images: {
    hero: "/api/carousels/1/images/hero",
    slides: ["/api/carousels/1/images/slide_1.jpg"],
  },
  layout: {
    badge_label: "Cybersecurity",
    swipe_text: "Swipe →",
    progress_segments: 10,
  },
  theme_name: "cybersecurity",
};

describe("FALLBACK_DESIGN_TOKENS", () => {
  // Scenario: Fallback design tokens match schema
  it("validates against carouselDesignResponseSchema", () => {
    const result = carouselDesignResponseSchema.safeParse(
      FALLBACK_DESIGN_TOKENS,
    );
    expect(result.success).toBe(true);
  });
});

describe("designTokensToCssVars", () => {
  // Scenario: Design tokens convert to CSS custom properties
  it("maps each color field to the corresponding CSS variable", () => {
    const result = designTokensToCssVars(MOCK_DESIGN);

    expect(result[BLOG_CSS_VARS.PRIMARY]).toBe(MOCK_DESIGN.colors.primary);
    expect(result[BLOG_CSS_VARS.ACCENT]).toBe(MOCK_DESIGN.colors.accent);
    expect(result[BLOG_CSS_VARS.BG]).toBe(MOCK_DESIGN.colors.bg);
    expect(result[BLOG_CSS_VARS.TEXT]).toBe(MOCK_DESIGN.colors.text);
    expect(result[BLOG_CSS_VARS.TEXT_MUTED]).toBe(
      MOCK_DESIGN.colors.text_muted,
    );
    expect(result[BLOG_CSS_VARS.TEXT_DIM]).toBe(MOCK_DESIGN.colors.text_dim);
    expect(result[BLOG_CSS_VARS.BORDER]).toBe(MOCK_DESIGN.colors.border);
    expect(result[BLOG_CSS_VARS.GLOW]).toBe(MOCK_DESIGN.colors.glow);
  });

  it("maps each typography field to the corresponding CSS variable", () => {
    const result = designTokensToCssVars(MOCK_DESIGN);

    expect(result[BLOG_CSS_VARS.FONT_HEADING]).toBe(
      MOCK_DESIGN.typography.font_family_heading,
    );
    expect(result[BLOG_CSS_VARS.FONT_BODY]).toBe(
      MOCK_DESIGN.typography.font_family_body,
    );
    expect(result[BLOG_CSS_VARS.FONT_BADGE]).toBe(
      MOCK_DESIGN.typography.font_family_badge,
    );
  });

  it("produces exactly 11 CSS custom properties", () => {
    const result = designTokensToCssVars(MOCK_DESIGN);
    expect(Object.keys(result)).toHaveLength(11);
  });

  it("works with FALLBACK_DESIGN_TOKENS", () => {
    const result = designTokensToCssVars(FALLBACK_DESIGN_TOKENS);
    expect(result[BLOG_CSS_VARS.PRIMARY]).toBe("#3b82f6");
    expect(result[BLOG_CSS_VARS.BG]).toBe("#0a0e17");
  });
});
