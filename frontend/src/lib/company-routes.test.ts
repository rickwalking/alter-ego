/** Gherkin: tests/features/studio-per-deployment-ae0657.feature */
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { companyRoute, isCompanyPage } from "./company-routes";

const APP = join(process.cwd(), "src/app");
const PUBLIC = join(process.cwd(), "public");
const API_PREFIX = "/api/";

const COMPANY = [
  "/403",
  "/admin/users",
  "/auth/login",
  "/auth/logout",
  "/dashboard",
  "/dashboard/account/password",
  "/dashboard/analytics",
  "/dashboard/create",
  "/dashboard/create/[id]",
  "/dashboard/create/[id]/editor",
  "/dashboard/create/[id]/publish",
  "/dashboard/knowledge",
  "/dashboard/palettes",
  "/dashboard/personas",
  "/dashboard/queue",
  "/dashboard/rubrics",
  "/dashboard/workflow",
  "/login",
];

const PERSONAL = [
  "/",
  "/admin/companies",
  "/admin/companies/[key]",
  "/admin/companies/invite",
  "/blog",
  "/blog/[id]",
  "/book",
  "/carousels",
  "/carousels/[id]",
  "/chat",
  "/convite",
  "/dashboard/blog-posts",
  "/dashboard/blog-posts/[id]/edit",
  "/dashboard/calendar",
  "/dashboard/chat",
  "/dashboard/studio",
  "/partners",
  "/privacidade",
  "/privacy",
];

function byName(a: string, b: string): number {
  return a.localeCompare(b);
}

/** The address of every page and route handler, without the route groups. */
function appPaths(): string[] {
  return readdirSync(APP, { recursive: true, encoding: "utf8" })
    .filter((file) => /(^|\/)(page|route)\.tsx?$/.test(file))
    .map((file) => `/${file.replace(/(^|\/)(page|route)\.tsx?$/, "")}`)
    .map((path) => path.replace(/\/\([^)]+\)/g, "") || "/")
    .filter((path) => !path.startsWith(API_PREFIX))
    .sort(byName);
}

function publicFiles(): string[] {
  return readdirSync(PUBLIC, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => join(entry.parentPath, entry.name).slice(PUBLIC.length))
    .sort(byName);
}

describe("the pages and files of a company deployment", () => {
  // Scenario: Only listed pages and files are served
  it("has a decision for every page of the app", () => {
    expect(appPaths()).toEqual([...COMPANY, ...PERSONAL].sort(byName));
  });

  // Scenario: Only listed pages and files are served
  it("serves the company's pages and no other", () => {
    expect(appPaths().filter(isCompanyPage)).toEqual([...COMPANY].sort(byName));
    expect(PERSONAL.map(companyRoute)).toEqual(PERSONAL.map(() => "studio"));
  });

  // Scenario: Only listed pages and files are served
  it("serves only the company's files from the public folder", () => {
    const served = publicFiles().filter((file) => companyRoute(file) === null);
    const slides = [1, 2, 3, 4, 5, 6, 7, 8].map(
      (n) => `/business-profiles/seguros-de-vida/slide_${n}.webp`,
    );
    expect(served).toEqual([
      ...slides,
      "/company-icon.svg",
      "/seguros-de-vida-mark.svg",
    ]);
  });

  // Scenario: Only listed pages and files are served
  it("does not know a page or file nobody listed", () => {
    expect(companyRoute("/new-page")).toBe("studio");
    expect(companyRoute("/dashboard/new-page")).toBe("studio");
    expect(companyRoute("/new-photo.jpg")).toBe("missing");
  });

  // Scenario: Only listed pages and files are served
  it.each([
    "/%61bout-pedro.jpg",
    "/about-pedro%2Ejpg",
    "/%72edesign.html",
    "/login/..%2fabout-pedro.jpg",
    "/business-profiles/..%2Fabout-pedro.jpg",
    "/%62log",
  ])("does not find the encoded address %s", (path) => {
    expect(companyRoute(path)).toBe("missing");
  });
});
