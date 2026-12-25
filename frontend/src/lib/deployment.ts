/** The profile of the personal deployment, and what an unset key means. */
const PERSONAL_PROFILE_KEY = "pedro";

/**
 * True when this deployment serves the personal profile. Server only: the key
 * is a runtime variable of the container, shared with the backend.
 */
export function isPersonalDeployment(): boolean {
  const key = process.env.BUSINESS_PROFILE_KEY?.trim();
  return !key || key === PERSONAL_PROFILE_KEY;
}

/**
 * The companies the personal installation serves besides its own, an empty list
 * by default. The backend reads the same variable and checks every choice.
 */
export function servedCompanies(): readonly string[] {
  if (!isPersonalDeployment()) {
    return [];
  }
  const listed = process.env.BUSINESS_PROFILE_TENANTS ?? "";
  return listed
    .split(",")
    .map((key) => key.trim())
    .filter((key) => key !== "");
}

/**
 * The host name of the studio's own address, where companies sign in and nothing
 * of the owner's site exists; without a scheme or port. Null, the default, means
 * there is no such address.
 */
export function studioHost(): string | null {
  const host = process.env.STUDIO_HOST?.trim().toLowerCase();
  return host && isPersonalDeployment() ? host : null;
}

/** Whether a request came to the studio's own address. */
export function isStudioHost(host: string | null): boolean {
  const studio = studioHost();
  return studio !== null && host?.toLowerCase().replace(/:\d+$/, "") === studio;
}
