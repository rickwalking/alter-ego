import { studioHost } from "@/lib/deployment";

/** The studio's own address, for links sent to a company; null when it has none. */
export function studioAddress(): string | null {
  const host = studioHost();
  return host === null ? null : `https://${host}`;
}
