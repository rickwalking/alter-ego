/**
 * Built files stay a year in the browser, pages do not, and both server configs say the
 * same. Gherkin: tests/features/picture-caching-ae0770.feature
 */
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import nextConfig from "../../next.config";

const NGINX_DIR = join(import.meta.dirname, "..", "..", "..", "nginx");
const CONFIGS = ["nginx.conf", "nginx.conf.ssl"];
const YEAR = 'public, max-age=31536000, immutable"';

function configOf(name: string): string {
  return readFileSync(join(NGINX_DIR, name), "utf8");
}

/** The lines of one location, without the space before them. */
function linesOf(config: string, location: string): string[] {
  const start = config.lastIndexOf(`location ${location} {`);
  if (start < 0) throw new Error(`no location ${location}`);
  return config
    .slice(start, config.indexOf("}", start))
    .split("\n")
    .map((line) => line.trim());
}

/** The server that serves the site: the last one of the file. */
function siteHeaders(config: string): string[] {
  const site = config.slice(config.lastIndexOf("    server {"));
  return site
    .slice(0, site.indexOf("location "))
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.startsWith("add_header "));
}

// Scenario: Built files stay a year and pages do not
describe.each(CONFIGS)("caching in %s", (name) => {
  const config = configOf(name);

  it("keeps built files for a year, but never an error", () => {
    const lines = linesOf(config, "/_next/static/");
    expect(lines).toContain("proxy_hide_header Cache-Control;");
    expect(lines).toContain(
      "add_header Cache-Control $built_file_cache always;",
    );
    expect(config).toMatch(/default\s+"no-store";/);
    expect(config).toContain(`~^(200|206|304)$ "${YEAR}`);
  });

  it("repeats every security header for built files", () => {
    const headers = siteHeaders(config);
    expect(headers.length).toBeGreaterThanOrEqual(3);
    expect(linesOf(config, "/_next/static/")).toEqual(
      expect.arrayContaining(headers),
    );
  });

  it("leaves the header of optimized images to Next.js", () => {
    const lines = linesOf(config, "= /_next/image").join("\n");
    expect(lines).toContain("proxy_pass http://frontend;");
    expect(lines).not.toMatch(/Cache-Control|expires|add_header/);
  });

  it("keeps pages out of every cache", () => {
    expect(linesOf(config, "/")).toContain(
      'add_header Cache-Control "private, no-cache, no-store, must-revalidate" always;',
    );
  });
});

// Scenario: The site's own header leaves built files alone
describe("the Cache-Control rule of the site", () => {
  it.each([
    ["/_next/static/chunks/a.js", false],
    ["/_next/image", false],
    ["/dashboard", true],
    ["/", true],
  ])("for %s it applies: %s", async (path, applies) => {
    const rules = (await nextConfig.headers?.()) ?? [];
    const sources = rules
      .filter((rule) =>
        rule.headers.some((each) => each.key === "Cache-Control"),
      )
      .map((rule) => new RegExp(`^${rule.source}$`));
    expect(sources).toHaveLength(1);
    expect(sources.some((source) => source.test(path))).toBe(applies);
  });
});
