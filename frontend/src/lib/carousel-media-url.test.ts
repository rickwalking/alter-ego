import { describe, it, expect } from "vitest";
import { PICTURE_WIDTHS } from "@/constants/pictures";
import {
  appendCacheBuster,
  libraryThumbnail,
  slideUrlsForPublishPanel,
  smallPicture,
  toAuthenticatedPreviewSlideUrl,
  toPublicCarouselImageUrl,
} from "@/lib/carousel-media-url";

describe("carousel-media-url", () => {
  it("appends cache buster with ? when no query exists", () => {
    expect(
      appendCacheBuster("/api/carousels/id/images/slide_1.jpg", "v1"),
    ).toBe("/api/carousels/id/images/slide_1.jpg?v=v1");
  });

  it("appends cache buster with & when lang query exists", () => {
    expect(
      appendCacheBuster(
        "/api/carousels/id/preview/images/slide_1.jpg?lang=pt",
        "v1",
      ),
    ).toBe("/api/carousels/id/preview/images/slide_1.jpg?lang=pt&v=v1");
  });

  it("rewrites public hero paths to authenticated preview routes", () => {
    expect(
      toAuthenticatedPreviewSlideUrl(
        "/api/carousels/proj-1/images/slide_1",
        "proj-1",
        "pt",
      ),
    ).toBe("/api/carousels/proj-1/preview/images/slide_1.jpg?lang=pt");
  });

  it("rewrites rendered slide paths to authenticated preview routes", () => {
    expect(
      toAuthenticatedPreviewSlideUrl(
        "/api/carousels/proj-1/slide-images/pt/slide_2.jpg",
        "proj-1",
        "en",
      ),
    ).toBe("/api/carousels/proj-1/preview/images/slide_2.jpg?lang=en");
  });

  // Scenario: Listing card maps an owner-only preview hero to the public route
  it("rewrites authenticated preview URLs to public image routes keeping lang", () => {
    expect(
      toPublicCarouselImageUrl(
        "/api/carousels/proj-1/preview/images/hero.jpg?lang=pt",
      ),
    ).toBe("/api/carousels/proj-1/images/hero.jpg?lang=pt");
    expect(
      toPublicCarouselImageUrl(
        "/api/carousels/proj-1/preview/images/slide_2.jpg?v=1&lang=en",
      ),
    ).toBe("/api/carousels/proj-1/images/slide_2.jpg?lang=en");
    expect(
      toPublicCarouselImageUrl(
        "/api/carousels/proj-1/preview/images/slide_1.jpg?lang=fr",
      ),
    ).toBe("/api/carousels/proj-1/images/slide_1.jpg");
    expect(
      toPublicCarouselImageUrl(
        "/api/carousels/proj-1/preview/images/slide_1.jpg",
      ),
    ).toBe("/api/carousels/proj-1/images/slide_1.jpg");
    // Scenario: Public URLs without a lang keep working
    expect(
      toPublicCarouselImageUrl("/api/carousels/proj-1/images/slide_1.jpg"),
    ).toBe("/api/carousels/proj-1/images/slide_1.jpg");
    expect(
      toPublicCarouselImageUrl(
        "/api/carousels/proj-1/slide-images/pt/slide_1.jpg",
      ),
    ).toBe("/api/carousels/proj-1/slide-images/pt/slide_1.jpg");
  });

  it("builds publish panel slide URLs with preview routes and cache buster", () => {
    expect(
      slideUrlsForPublishPanel({
        projectId: "proj-1",
        paths: ["/api/carousels/proj-1/preview/images/slide_1.jpg?lang=pt"],
        language: "pt",
        updatedAt: "2026-04-20T00:00:00Z",
      }),
    ).toEqual([
      "/api/carousels/proj-1/preview/images/slide_1.jpg?lang=pt&v=2026-04-20T00%3A00%3A00Z",
    ]);
  });

  // Scenario: A slide of the review carries the version of its file
  // Scenario: A slide without a known version is asked for again
  it("names the version of each file, or else the time of the carousel", () => {
    expect(
      slideUrlsForPublishPanel({
        projectId: "p1",
        paths: ["slide_1.jpg", "slide_2.jpg", "hero.jpg"],
        language: "en",
        updatedAt: "now",
        versions: {
          pt: { "slide_2.jpg": "7-7" },
          en: { "slide_1.jpg": "5-9" },
        },
      }),
    ).toEqual([
      "/api/carousels/p1/preview/images/slide_1.jpg?lang=en&v=5-9",
      "/api/carousels/p1/preview/images/slide_2.jpg?lang=en&v=now",
      "hero.jpg?v=now",
    ]);
  });

  // Scenario: Lists and libraries ask for small pictures
  it("asks for small copies of the site's own pictures only", () => {
    const own = "/api/blog-images/p1/a.png";
    expect(smallPicture(own, PICTURE_WIDTHS.CARD)).toBe(`${own}?w=640`);
    expect(smallPicture(`${own}?v=1`, PICTURE_WIDTHS.THUMB)).toBe(
      `${own}?v=1&w=264`,
    );
    expect(libraryThumbnail("a1")).toBe(
      "/api/carousels/creator-assets/a1/image?w=264",
    );
    for (const other of ["https://cdn.example.com/a.png", "/logo.png", ""]) {
      expect(smallPicture(other, PICTURE_WIDTHS.CARD)).toBe(other);
    }
  });

  // Scenario: A public address keeps its version
  it("keeps the language and version of a public address", () => {
    const cover = "/api/carousels/p1/images/slide_1.jpg";
    expect(toPublicCarouselImageUrl(`${cover}?lang=en&v=5-9&x=1`)).toBe(
      `${cover}?lang=en&v=5-9`,
    );
  });
});
