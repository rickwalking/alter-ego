import { MS_PER_DAY } from "@/constants/time";
import type { CompanyInstagram } from "@/schemas/company-instagram";

const SOON_DAYS = 10;

/** What the company should be told about its connection, if anything. */
export type Attention = "problem" | "ends" | "renewal";

/** The worst first. A renewal that failed once is tried again the next day. */
export function attentionOf(
  connection: CompanyInstagram,
  now: number,
): Attention | null {
  if (!connection.connected) return null;
  if (connection.problem !== null) return "problem";
  const ends = Date.parse(connection.expires_at ?? "");
  if (ends - now < SOON_DAYS * MS_PER_DAY) return "ends";
  return connection.renewal_problem === null ? null : "renewal";
}

/** How many days are left, counting the one that has begun. */
export function daysLeft(connection: CompanyInstagram, now: number): number {
  const ends = Date.parse(connection.expires_at ?? "");
  return Math.max(1, Math.ceil((ends - now) / MS_PER_DAY));
}
