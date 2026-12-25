/** Constants for server-side data fetching (server-fetch helpers). */

export const SERVER_FETCH = {
  /** Default page size for public project listings. */
  DEFAULT_PROJECT_LIMIT: 20,
  /** Only finished projects are shown publicly. */
  COMPLETED_STATUS: "completed",
  /** Public carousel gallery page size. */
  PUBLIC_CAROUSEL_PAGE_SIZE: 12,
  /** Homepage feed time limit; leaves a second of its 3 s render budget. */
  HOME_FEED_TIMEOUT_MS: 2000,
} as const;

/** Every homepage feed: fresh, and given up in time. */
export const HOME_FEED_OPTIONS = {
  cache: "no-store",
  timeoutMs: SERVER_FETCH.HOME_FEED_TIMEOUT_MS,
} as const;
