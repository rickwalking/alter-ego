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
