import type { Page, Route } from "@playwright/test";
import { accessTokenCookie, craftAdminToken } from "./auth-baseline-tokens";

/**
 * The studio's API for the saved-covers suite, answered in the browser: saved
 * covers that can be hidden, one library photo, and one finished carousel.
 */
export const STUDIO_PROJECT = "dd11bb22-0000-4000-8000-000000000001";
export const STUDIO_PHOTO = "dd11bb22-0000-4000-8000-0000000000aa";
export const LOCK_VERSION = 3;

/** Every page renews the sign-in by itself: not something the studio is asked. */
const RENEW_PATH = "/api/auth/renew";
const CREATED_AT = "2026-10-20T10:00:00Z";
const COLORS = ["#0f766e", "#7c2d12", "#4338ca", "#a16207", "#9d174d"];

export interface StudioCall {
  method: string;
  path: string;
  body: unknown;
}

/** What the studio was asked to change, in order. */
export interface Studio {
  calls: StudioCall[];
  coverIds: string[];
}

/** How the studio answers the list of saved covers. */
export type SavedCoversAnswer = "listed" | "loading" | "failed" | "not mine";

function picture(index: number): string {
  const color = COLORS[index % COLORS.length] ?? "#0f766e";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350"><rect width="1080" height="1350" fill="${color}"/><circle cx="540" cy="560" r="230" fill="#ffffff55"/><rect x="250" y="850" width="580" height="500" rx="200" fill="#ffffff55"/></svg>`;
}

const PROJECT = {
  id: STUDIO_PROJECT,
  topic: "Agentes de IA em produção",
  title: "Agentes de IA em produção",
  title_en: "AI agents in production",
  subtitle: null,
  subtitle_en: null,
  audience: "Devs",
  niche: "IA",
  theme: "auto",
  language: "pt",
  status: "completed",
  content_mode: "pov",
  current_phase: "published",
  phase_status: "approved",
  primary_color: null,
  accent_color: null,
  background_color: null,
  blog_markdown: null,
  caption: "Legenda",
  pdf_path: "/output/carousel.pdf",
  created_at: CREATED_AT,
  updated_at: CREATED_AT,
};

const WORKFLOW = {
  project_id: STUDIO_PROJECT,
  lock_version: LOCK_VERSION,
  workflow_status: "approved_for_publish",
  current_phase: "published",
  phase_status: "approved",
  slide_drafts: [],
  localized_slides: [
    {
      slide_index: 1,
      slide_type: "cover",
      presentation_pt: { heading: "Agentes" },
      presentation_en: { heading: "Agents" },
    },
  ],
  review_issues: [],
};

const GENERATIONS = {
  carousel_used: 0,
  carousel_cap: 4,
  month_used: 100,
  month_cap: 100,
  carousel_attempts: 0,
  carousel_attempt_cap: 12,
  month_attempts: 100,
  month_attempt_cap: 300,
  generations: [],
};

const ME = {
  id: "baseline-admin",
  email: "admin@baseline.test",
  full_name: "Admin",
  role: "admin",
};

function coverId(index: number): string {
  return `ee11bb22-0000-4000-8000-0000000000${String(index + 10)}`;
}

/**
 * Sign an admin in and answer the studio's API with ``covers`` saved covers.
 * With "not mine" the carousel offers them but the admin's own library is empty.
 */
export async function openStudio(
  page: Page,
  covers: number,
  library: SavedCoversAnswer = "listed",
): Promise<Studio> {
  const coverIds = Array.from({ length: covers }, (_, index) => coverId(index));
  const studio: Studio = { calls: [], coverIds };
  let current = STUDIO_PHOTO;
  let offered: readonly string[] = coverIds;

  const reads = (path: string): unknown => {
    const answers: Record<string, unknown> = {
      "/api/auth/me": ME,
      "/api/carousels/saved-covers": {
        items: (library === "listed" ? offered : []).map((asset_id) => ({
          asset_id,
          uses: Math.floor(coverIds.indexOf(asset_id) / 4),
          created_at: CREATED_AT,
        })),
      },
      "/api/carousels/creator-assets": {
        items: [{ id: STUDIO_PHOTO, role: "hook", created_at: CREATED_AT }],
      },
      [`/api/carousels/${STUDIO_PROJECT}`]: PROJECT,
      [`/api/carousels/${STUDIO_PROJECT}/workflow/state`]: WORKFLOW,
      [`/api/carousels/${STUDIO_PROJECT}/cover-generations`]: GENERATIONS,
      [`/api/carousels/${STUDIO_PROJECT}/cover-options`]: {
        project_id: STUDIO_PROJECT,
        current_asset_id: current,
        options: [
          { asset_id: STUDIO_PHOTO, source: "library", kind: "" },
          ...offered.map((asset_id) => ({
            asset_id,
            source: "saved",
            kind: "ai_image",
          })),
        ],
      },
    };
    return answers[path];
  };

  const change = (call: StudioCall): unknown => {
    studio.calls.push(call);
    if (call.method === "PATCH") {
      const id = call.path.split("/").at(-1) ?? "";
      const { hidden: hide } = call.body as { hidden: boolean };
      const kept = offered.filter((cover) => cover !== id);
      offered = hide
        ? kept
        : coverIds.filter((c) => c === id || kept.includes(c));
      return null;
    }
    if (call.method === "PUT") {
      current = (call.body as { asset_id: string }).asset_id;
      return {
        project_id: STUDIO_PROJECT,
        status: "completed",
        current_asset_id: current,
        artifact_version: "v2",
      };
    }
    return PROJECT;
  };

  const respond = async (route: Route): Promise<void> => {
    const request = route.request();
    const { pathname: path } = new URL(request.url());
    if (path.endsWith("/image")) {
      const index = coverIds.findIndex((id) => path.includes(id));
      await route.fulfill({
        contentType: "image/svg+xml",
        body: picture(index < 0 ? COLORS.length - 1 : index),
      });
      return;
    }
    if (path === "/api/carousels/saved-covers" && library === "loading") {
      return;
    }
    if (path === "/api/carousels/saved-covers" && library === "failed") {
      await route.fulfill({ status: 500, json: { detail: "down" } });
      return;
    }
    if (path === RENEW_PATH) {
      await route.fulfill({ status: 204 });
      return;
    }
    if (request.method() !== "GET") {
      const body = change({
        method: request.method(),
        path,
        body: request.postDataJSON() as unknown,
      });
      await (body === null
        ? route.fulfill({ status: 204 })
        : route.fulfill({ json: body }));
      return;
    }
    const answer = reads(path);
    await (answer === undefined
      ? route.fulfill({ status: 404, json: { detail: "not found" } })
      : route.fulfill({ json: answer }));
  };

  await page.context().addCookies([accessTokenCookie(craftAdminToken())]);
  await page.route("**/api/**", respond);
  return studio;
}
