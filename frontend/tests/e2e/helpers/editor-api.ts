import type { Page, Route } from "@playwright/test";
import { accessTokenCookie, craftAdminToken } from "./auth-baseline-tokens";

/** The editor's API for one drawn carousel, answered in the browser. */
export const EDITED = "dd11bb22-0000-4000-8000-000000000002";

const EDITOR_PATH = `/api/carousels/${EDITED}/editor`;
const LANGUAGE = "pt";
const SLIDE = ".ig-slide-inner";

/** The texts of each slide by their path, as they are drawn. */
export type SlideTexts = Record<string, string>[];

function editorState(slides: SlideTexts): unknown {
  return {
    revision: 1,
    based_on: "first",
    saved_at: null,
    title: "Um carrossel",
    stage: "review",
    languages: [LANGUAGE],
    running: false,
    pictures: null,
    changed: false,
    files_pending: false,
    files: null,
    texts_final: false,
    on_instagram: false,
    fonts: [],
    slides: slides.map((texts, at) => ({
      index: at + 1,
      slide_type: "content",
      texts: { [LANGUAGE]: texts },
      sizes: {},
      approved: false,
      limits: {},
      changed: false,
      published: {},
    })),
    issues: [],
  };
}

/**
 * Sign an admin in and answer the editor of a carousel that is drawn as `drawing`. A save
 * stays on its way, so that the slide shows what the page itself does.
 */
export async function openEditor(
  page: Page,
  drawing: string,
  slides: SlideTexts,
): Promise<void> {
  const answers: Record<string, unknown> = {
    "/api/auth/me": {
      id: "baseline-admin",
      email: "admin@baseline.test",
      full_name: "Admin",
      role: "admin",
    },
    [EDITOR_PATH]: editorState(slides),
    [`${EDITOR_PATH}/drawing/${LANGUAGE}`]: {
      revision: 1,
      page: drawing,
      slide_selector: SLIDE,
      page_width: 1080,
      page_height: 1350,
    },
    [`${EDITOR_PATH}/versions`]: [],
    [`${EDITOR_PATH}/picture-requests`]: { requests: [], left: 0, style: "" },
  };
  const respond = async (route: Route): Promise<void> => {
    if (route.request().method() === "PUT") {
      return;
    }
    const { pathname: path } = new URL(route.request().url());
    const isRead = path.includes("/readability/");
    const answer = isRead ? [] : answers[path];
    await (answer === undefined
      ? route.fulfill({ status: 404, json: { detail: "none" } })
      : route.fulfill({ json: answer }));
  };
  await page.route("**/api/**", respond);
  await page.route("https://fonts.googleapis.com/**", (route) => route.abort());
  await page.context().addCookies([accessTokenCookie(craftAdminToken())]);
  await page.goto(`/dashboard/create/${EDITED}/editor`);
}
