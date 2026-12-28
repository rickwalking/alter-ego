/**
 * nginx counts pictures apart from the other requests: a review page loads about
 * twenty at once, and the people of one office share an address. Checks both
 * server configs, and which addresses the picture location takes.
 */
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const NGINX_DIR = join(import.meta.dirname, "..", "..", "..", "nginx");
const CONFIGS = ["nginx.conf", "nginx.conf.ssl"];
const PICTURE_LOCATION =
  /location ~ (\S+) \{\s+limit_req zone=pictures burst=(\d+) nodelay;/;
const THREE_REVIEW_PAGES = 60;

/** The addresses the picture location takes, and how many may come at once. */
function pictureLocation(name: string): { takes: RegExp; burst: number } {
  const config = readFileSync(join(NGINX_DIR, name), "utf8");
  const found = PICTURE_LOCATION.exec(config);
  if (!found) throw new Error(`${name} has no location for pictures`);
  return { takes: new RegExp(found[1] ?? ""), burst: Number(found[2]) };
}

// Scenario: Three people behind one address open the review
describe.each(CONFIGS)("pictures in %s", (name) => {
  const { takes, burst } = pictureLocation(name);

  it("lets three review pages load at once", () => {
    expect(burst).toBeGreaterThanOrEqual(THREE_REVIEW_PAGES);
  });

  it.each([
    "/api/carousels/p1/images/slide_1.jpg",
    "/api/carousels/p1/preview/images/slide_1.jpg",
    "/api/carousels/p1/slide-images/pt/slide_1.jpg",
    "/api/carousels/saved-covers/a1/image",
    "/api/carousels/creator-assets/a1/image",
    "/api/carousels/p1/editor/files/images/slide_1.jpg",
    "/api/blog-images/b1/cover.jpg",
  ])("counts %s as a picture", (address) => {
    expect(takes.test(address)).toBe(true);
  });

  it.each([
    "/api/carousels/p1",
    "/api/carousels/p1/workflow/resume",
    "/api/carousels/p1/cover-generations",
    "/api/carousels/p1/creator-asset/upload",
    "/api/carousels/p1/editor/picture-requests",
    "/api/auth/login",
  ])("keeps the stricter limit for %s", (address) => {
    expect(takes.test(address)).toBe(false);
  });
});
