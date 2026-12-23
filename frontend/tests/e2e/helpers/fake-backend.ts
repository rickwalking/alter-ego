import { createServer, type RequestListener, type Server } from "node:http";

/** Where the homepage-resilience app server looks for its backend. */
export const FAKE_BACKEND = { HOST: "127.0.0.1", PORT: 3108 } as const;

export const FAKE_POST_TITLES = [
  "First published post",
  "Second published post",
  "Third published post",
] as const;

const JSON_HEADERS = { "Content-Type": "application/json" };
const POSTS_FEED = "/api/public/blog-posts?";
const CAROUSELS_FEED = "/api/carousels?";

function listing(items: Record<string, unknown>[]): string {
  return JSON.stringify({ items, total: items.length, limit: 20, offset: 0 });
}

function publishedPost(title: string, index: number): Record<string, unknown> {
  return {
    id: `aa11bb22-0000-4000-8000-00000000000${index}`,
    slug: `post-${index}`,
    title,
    excerpt: `Summary of post ${index}`,
    published_at: "2026-10-19T10:00:00Z",
    keywords: [],
    origin: "standalone",
  };
}

/** Accepts the connection and never replies. */
export const neverReplies: RequestListener = () => undefined;

/** Answers both feeds with no items. */
export const repliesEmpty: RequestListener = (_req, res) => {
  res.writeHead(200, JSON_HEADERS).end(listing([]));
};

/** Published posts, an empty carousel feed, and 404 for everything else. */
export const repliesWithPosts: RequestListener = (req, res) => {
  const url = req.url ?? "";
  if (url.startsWith(POSTS_FEED)) {
    const items = FAKE_POST_TITLES.map(publishedPost);
    res.writeHead(200, JSON_HEADERS).end(listing(items));
    return;
  }
  if (url.startsWith(CAROUSELS_FEED)) {
    repliesEmpty(req, res);
    return;
  }
  res.writeHead(404).end();
};

export async function startFakeBackend(
  listener: RequestListener,
): Promise<Server> {
  const server = createServer(listener);
  await new Promise<void>((resolve, reject) => {
    server.once("error", reject);
    server.listen(FAKE_BACKEND.PORT, FAKE_BACKEND.HOST, resolve);
  });
  return server;
}

export async function stopFakeBackend(server: Server): Promise<void> {
  server.closeAllConnections();
  await new Promise((resolve) => {
    server.close(resolve);
  });
}
