/** The production servers of the backend-free suites, all from one build. */
export const APP_SERVERS = {
  /** The personal site with no scheduler link: what ships first. */
  UNCONFIGURED: { port: 3107, env: { SCHEDULER_URL: "" } },
  /** The personal site with a scheduler link. */
  CONFIGURED: {
    port: 3109,
    env: { SCHEDULER_URL: "https://cal.com/example/intro" },
  },
  /** A deployment that serves a company profile. */
  COMPANY: { port: 3110, env: { BUSINESS_PROFILE_KEY: "seguros-de-vida" } },
} as const;

export function appUrl(server: { port: number }): string {
  return `http://localhost:${server.port}`;
}
