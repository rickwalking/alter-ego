/** Gherkin: tests/features/company-screens-ae0803.feature */
import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { z } from "zod";
import { DASHBOARD_SIDEBAR_SECTIONS } from "@/components/organisms/constants";
import {
  servedCompanySections,
  visibleSidebarSections,
} from "@/components/organisms/neon-sidebar-parts";
import en from "@/i18n/locales/en.json";
import { apiCallOwnerOnly, type ApiError } from "@/lib/api-client";
import { studioAddress } from "@/lib/studio-address";
import type { SidebarSection } from "@/schemas/neon-sidebar";
import { render, screen } from "@/test/utils";
import ForbiddenPage from "./403/page";
import StudioPage from "./dashboard/studio/page";

const CREATED = "c-ana000000001";
const FORWARDED = "x-middleware-request-x-studio-company";

const { company, redirect, verifyAccessToken } = vi.hoisted(() => ({
  company: { header: null as string | null },
  redirect: vi.fn<(path: string) => never>(),
  verifyAccessToken: vi.fn<(token: string) => Promise<unknown>>(),
}));
vi.mock("next/headers", () => ({
  headers: () =>
    Promise.resolve(
      new Headers(company.header ? { "x-studio-company": company.header } : {}),
    ),
}));
vi.mock("next/navigation", async (importOriginal) => ({
  ...(await importOriginal<typeof import("next/navigation")>()),
  redirect,
}));
vi.mock("next-intl/server", () => ({
  getTranslations: () =>
    Promise.resolve((key: keyof typeof en.auth) => en.auth[key]),
}));
vi.mock("react/compiler-runtime", () => ({
  c: (size: number) =>
    Array.from({ length: size }, () => Symbol.for("react.memo_cache_sentinel")),
}));
vi.mock("@/modules/identity", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/modules/identity")>()),
  verifyAccessToken,
}));

const { middleware } = await import("@/middleware");

function visit(path: string, cookie = ""): ReturnType<typeof middleware> {
  return middleware(
    new NextRequest(`http://localhost:3000${path}`, { headers: { cookie } }),
  );
}

function pagesOf(sections: SidebarSection[]): string[] {
  return sections.flatMap(({ items }) => items.map(({ href }) => href));
}

beforeEach(() => {
  company.header = null;
  vi.stubEnv("BUSINESS_PROFILE_KEY", "");
  vi.stubEnv("BUSINESS_PROFILE_TENANTS", "");
});
afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe("a company made in the studio", () => {
  // Scenario: The menu of a studio made here
  it("has its settings in the menu, which no other studio has", () => {
    const sections = DASHBOARD_SIDEBAR_SECTIONS;
    const settings = "/dashboard/studio";
    expect(pagesOf(servedCompanySections(sections, CREATED))).toContain(
      settings,
    );
    expect(
      pagesOf(servedCompanySections(sections, "seguros-de-vida")),
    ).not.toContain(settings);
    expect(pagesOf(visibleSidebarSections(sections, true, true))).not.toContain(
      settings,
    );
  });

  it("is served without being listed in the settings", async () => {
    verifyAccessToken.mockResolvedValue({ role: "admin" });
    const cookie = `access_token=t; studio_company=${CREATED}`;
    const response = await visit("/dashboard/studio", cookie);
    expect(response.headers.get("location")).toBeNull();
    expect(response.headers.get(FORWARDED)).toBe(CREATED);
  });

  it("opens the settings only for such a company", async () => {
    company.header = CREATED;
    await StudioPage({ searchParams: Promise.resolve({}) });
    expect(redirect).not.toHaveBeenCalled();
    company.header = null;
    await StudioPage({ searchParams: Promise.resolve({}) });
    expect(redirect).toHaveBeenCalledWith("/dashboard/create");
  });

  // Scenario: An invited person sets their studio up
  it("opens the link of an invitation to anybody, as nobody's page", async () => {
    const response = await visit("/convite");
    expect(response.headers.get("location")).toBeNull();
    expect(response.headers.get(FORWARDED)).toBe("guest");
  });

  // Scenario: The owner invites somebody
  it("sends people to the studio's own address when it has one", () => {
    vi.stubEnv("STUDIO_HOST", "");
    expect(studioAddress()).toBeNull();
    vi.stubEnv("STUDIO_HOST", "studio.example.com");
    expect(studioAddress()).toBe("https://studio.example.com");
  });
});

describe("a paused company", () => {
  // Scenario: The people of a paused company
  it("leads its people to the page that says so", async () => {
    const location = { href: "", pathname: "/dashboard/create", search: "" };
    vi.stubGlobal("location", location);
    const body = { code: "company_paused", message: "paused" };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(Response.json(body, { status: 403 })),
    );
    await expect(
      apiCallOwnerOnly("/api/carousels", z.object({})),
    ).rejects.toMatchObject({ status: 403 } satisfies Partial<ApiError>);
    expect(location.href).toBe("/403?reason=paused");
  });

  it.each([
    [{ reason: "paused" }, en.auth.pausedTitle, "/logout"],
    [{}, en.auth.forbiddenTitle, "/"],
  ])("says why the page is closed: %j", async (reason, title, href) => {
    render(await ForbiddenPage({ searchParams: Promise.resolve(reason) }));
    expect(screen.getByRole("heading", { name: title })).toBeInTheDocument();
    expect(screen.getByRole("link")).toHaveAttribute(
      "href",
      expect.stringContaining(href),
    );
  });
});
