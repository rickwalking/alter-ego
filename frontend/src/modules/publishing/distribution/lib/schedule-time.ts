import { MS_PER_MINUTE } from "@/constants/time";
import { SCHEDULE_TIME_ZONE } from "@/constants/instagram-schedule";

const OFFSET_PARTS = {
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
} as const;

/** The zone's UTC offset in minutes at ``at`` (Brasília: -180). */
function zoneOffsetMinutes(at: Date, timeZone: string): number {
  const parts = new Intl.DateTimeFormat("en-US", {
    ...OFFSET_PARTS,
    timeZone,
  }).formatToParts(at);
  const part = (type: Intl.DateTimeFormatPartTypes): number =>
    Number(parts.find((entry) => entry.type === type)?.value);
  const wall = Date.UTC(
    part("year"),
    part("month") - 1,
    part("day"),
    part("hour"),
    part("minute"),
  );
  return Math.round((wall - at.getTime()) / MS_PER_MINUTE);
}

/**
 * The UTC ISO moment of a Brasília wall time (``YYYY-MM-DD`` and ``HH:MM``),
 * or null when either is missing or invalid.
 */
export function brasiliaToIso(date: string, time: string): string | null {
  const guess = new Date(`${date}T${time}:00Z`);
  if (!date || !time || Number.isNaN(guess.getTime())) {
    return null;
  }
  const offset = zoneOffsetMinutes(guess, SCHEDULE_TIME_ZONE);
  return new Date(guess.getTime() - offset * MS_PER_MINUTE).toISOString();
}

/** ``ter., 10/12, 18:00``: the scheduled moment in Brasília time. */
export function formatScheduledAt(iso: string, locale: string): string {
  return new Intl.DateTimeFormat(locale, {
    timeZone: SCHEDULE_TIME_ZONE,
    weekday: "short",
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(new Date(iso));
}
