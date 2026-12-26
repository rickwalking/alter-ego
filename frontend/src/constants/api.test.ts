import { describe, it, expect } from "vitest";
import {
  API_ENDPOINTS,
  ROUTE_PATHS,
  BLOG_LANGUAGES,
  DEFAULT_BLOG_LANGUAGE,
} from "@/constants/api";

describe("API_ENDPOINTS", () => {
  // Scenario: API endpoints generate correct carousel URLs
  it("generates CAROUSEL_BLOG_LANG URL with id and language", () => {
    expect(API_ENDPOINTS.CAROUSEL_BLOG_LANG("abc-123", "pt")).toBe(
      "/api/carousels/abc-123/blog/pt",
    );
  });

  it("generates CAROUSEL_BLOG_LANG URL for English", () => {
    expect(API_ENDPOINTS.CAROUSEL_BLOG_LANG("xyz", "en")).toBe(
      "/api/carousels/xyz/blog/en",
    );
  });

  it("generates CAROUSEL_DESIGN URL", () => {
    expect(API_ENDPOINTS.CAROUSEL_DESIGN("id1")).toBe(
      "/api/carousels/id1/design",
    );
  });

  it("generates CAROUSEL_SLIDES URL", () => {
    expect(API_ENDPOINTS.CAROUSEL_SLIDES("id1")).toBe(
      "/api/carousels/id1/slides",
    );
  });

  it("generates CAROUSEL_IMAGE URL", () => {
    expect(API_ENDPOINTS.CAROUSEL_IMAGE("id1", "hero")).toBe(
      "/api/carousels/id1/images/hero",
    );
  });

  it("generates CAROUSEL_IMAGE URL with extension", () => {
    expect(API_ENDPOINTS.CAROUSEL_IMAGE("id1", "slide_1.jpg")).toBe(
      "/api/carousels/id1/images/slide_1.jpg",
    );
  });

  it("generates CAROUSEL_PREVIEW_BLOG URL", () => {
    expect(API_ENDPOINTS.CAROUSEL_PREVIEW_BLOG("id1", "pt")).toBe(
      "/api/carousels/id1/preview/blog/pt",
    );
  });

  it("generates CAROUSEL_PREVIEW_DESIGN URL", () => {
    expect(API_ENDPOINTS.CAROUSEL_PREVIEW_DESIGN("id1", "en")).toBe(
      "/api/carousels/id1/preview/design/en",
    );
  });

  it("generates CAROUSEL_PREVIEW_IMAGE URL", () => {
    expect(API_ENDPOINTS.CAROUSEL_PREVIEW_IMAGE("id1", "slide_1.jpg")).toBe(
      "/api/carousels/id1/preview/images/slide_1.jpg",
    );
  });
});

describe("ROUTE_PATHS", () => {
  it("generates BLOG_POST path with slug", () => {
    expect(ROUTE_PATHS.BLOG_POST("abc123")).toBe("/blog/abc123");
  });
});

describe("DEFAULT_BLOG_LANGUAGE", () => {
  // Scenario: Default blog language is Portuguese
  it("matches BLOG_LANGUAGES.PORTUGUESE", () => {
    expect(DEFAULT_BLOG_LANGUAGE).toBe(BLOG_LANGUAGES.PORTUGUESE);
  });
});
