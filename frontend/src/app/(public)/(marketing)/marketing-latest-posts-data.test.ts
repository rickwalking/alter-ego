/**
 * The homepage feeds against a real local server that hangs.
 * Gherkin: tests/features/resilient-homepage-ae0671.feature
 */
import { createServer, type RequestListener, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { http, passthrough } from "msw";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { loadLandingFeeds } from "@/app/(public)/(marketing)/marketing-latest-posts-data";
import { API_ENDPOINTS } from "@/constants/api";
import { server as mswServer } from "@/test/mocks/server";

const LOOPBACK = "127.0.0.1";
const LOCAL_BACKEND = /^http:\/\/127\.0\.0\.1:/;
const LOCALE = "en";
const RENDER_BUDGET_MS = 3000;
const NO_FEEDS = { cards: [], carouselTotal: 0 };
const JSON_HEADERS = { "Content-Type": "application/json" };
const POST_TITLE = "Published post";
const POST_FEED = {
  items: [
    {
      id: "aa11bb22-0000-4000-8000-000000000005",
      slug: "published-post",
      title: POST_TITLE,
      keywords: [],
      origin: "standalone",
    },
  ],
  total: 1,
  limit: 5,
  offset: 0,
};

let backend: Server;
let requests: string[];

async function startBackend(reply: RequestListener): Promise<void> {
  requests = [];
  backend = createServer((req, res) => {
    requests.push(req.url ?? "");
    reply(req, res);
  });
  await new Promise<void>((resolve) => {
    backend.listen(0, LOOPBACK, resolve);
  });
  const { port } = backend.address() as AddressInfo;
  vi.stubEnv("NEXT_PUBLIC_API_URL", `http://${LOOPBACK}:${port}`);
}

/** The feeds, or a failure when they outlive the homepage's render budget. */
function loadWithinBudget(): ReturnType<typeof loadLandingFeeds> {
  return Promise.race([
    loadLandingFeeds(LOCALE),
    new Promise<never>((_resolve, reject) => {
      setTimeout(() => {
        reject(new Error(`feeds still pending after ${RENDER_BUDGET_MS} ms`));
      }, RENDER_BUDGET_MS);
    }),
  ]);
}

beforeEach(() => {
  mswServer.use(http.get(LOCAL_BACKEND, () => passthrough()));
});

afterEach(async () => {
  vi.unstubAllEnvs();
  backend.closeAllConnections();
  await new Promise((resolve) => {
    backend.close(resolve);
  });
});

describe("homepage feeds time limit (AE-0671)", () => {
  // Scenario: The backend never replies
  it("gives up on a backend that accepts connections and never replies", async () => {
    await startBackend(() => undefined);

    await expect(loadWithinBudget()).resolves.toEqual(NO_FEEDS);
    expect(requests).toHaveLength(2);
  });

  // Scenario: The backend stalls in the middle of a reply
  it("gives up on a reply whose body never arrives", async () => {
    await startBackend((_req, res) => {
      res.writeHead(200, JSON_HEADERS);
      res.flushHeaders();
    });

    await expect(loadWithinBudget()).resolves.toEqual(NO_FEEDS);
    expect(requests).toHaveLength(2);
  });

  // Scenario: Only the carousel feed hangs
  it("still returns the posts when only the carousel feed hangs", async () => {
    await startBackend((req, res) => {
      if (!req.url?.startsWith(API_ENDPOINTS.PUBLIC_BLOG_POSTS)) return;
      res.writeHead(200, JSON_HEADERS);
      res.end(JSON.stringify(POST_FEED));
    });

    const { cards, carouselTotal } = await loadWithinBudget();

    expect(cards.map((card) => card.title)).toEqual([POST_TITLE]);
    expect(carouselTotal).toBe(0);
  });
});
