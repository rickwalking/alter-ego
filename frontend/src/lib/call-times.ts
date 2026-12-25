import { toDateLocaleTag } from "@/lib/locale-format";
import type { CallTimes } from "@/schemas/chat";

/** The parameter that opens the scheduler's form with a time filled in. */
const SLOT_PARAM = "slot";

const DAYS_SHOWN = 3;
const TIMES_PER_DAY = 4;

export interface CallTime {
  /** The start in UTC, as the backend sent it. */
  start: string;
  /** The clock time for the visitor. */
  label: string;
  href: string;
}

export interface CallDay {
  label: string;
  times: CallTime[];
}

/** The time zone of the visitor's browser, for example `America/Sao_Paulo`. */
export function visitorTimeZone(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone;
}

/** The scheduler's form with the service and this time filled in. */
function slotLink(url: string, start: string): string {
  const link = new URL(url);
  link.searchParams.set(SLOT_PARAM, start);
  return link.href;
}

/** Up to `TIMES_PER_DAY` of them, spread from the first to the last. */
function spread(starts: readonly string[]): string[] {
  if (starts.length <= TIMES_PER_DAY) {
    return [...starts];
  }
  const step = (starts.length - 1) / (TIMES_PER_DAY - 1);
  const picked = Array.from({ length: TIMES_PER_DAY }, (_, index) =>
    Math.round(index * step),
  );
  return starts.filter((_, index) => picked.includes(index));
}

/** The times of each day, by the day's label, in the order of `starts`. */
function groupByDay(
  starts: readonly string[],
  day: Intl.DateTimeFormat,
): Map<string, string[]> {
  const byDay = new Map<string, string[]>();
  for (const start of starts) {
    const label = day.format(new Date(start));
    byDay.set(label, [...(byDay.get(label) ?? []), start]);
  }
  return byDay;
}

/**
 * A few open times on the first open days. Days and clock times are those of
 * `timeZone`, written in `locale`.
 */
export function nextCallDays(
  { url, starts }: CallTimes,
  locale: string,
  timeZone: string,
): CallDay[] {
  const tag = toDateLocaleTag(locale);
  const day = new Intl.DateTimeFormat(tag, {
    weekday: "long",
    day: "numeric",
    month: "long",
    timeZone,
  });
  const clock = new Intl.DateTimeFormat(tag, {
    hour: "numeric",
    minute: "2-digit",
    timeZone,
  });
  return [...groupByDay(starts, day)]
    .slice(0, DAYS_SHOWN)
    .map(([label, ofDay]) => ({
      label,
      times: spread(ofDay).map((start) => ({
        start,
        label: clock.format(new Date(start)),
        href: slotLink(url, start),
      })),
    }));
}
