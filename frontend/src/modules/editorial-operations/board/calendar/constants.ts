import type { CSSProperties } from "react";
import type {
  CalendarContentType,
  CalendarStatusType,
  CalendarView,
} from "./types";

export const CALENDAR_COLORS = {
  cyan: "rgb(var(--rgb-accent))",
  cD: "rgb(var(--rgb-accent) / 0.12)",
  cG: "rgb(var(--rgb-accent) / 0.08)",
  magenta: "rgb(var(--rgb-magenta))",
  teal: "rgb(var(--rgb-teal))",
  amber: "rgb(var(--rgb-amber))",
  purple: "rgb(var(--rgb-purple))",
  green: "rgb(var(--rgb-green))",
  aD: "rgb(var(--rgb-amber) / 0.12)",
  pD: "rgb(var(--rgb-purple) / 0.12)",
  bg: "rgb(var(--rgb-ground))",
  card: "rgb(var(--rgb-card))",
  txt: "rgb(var(--rgb-fg) / 0.88)",
  tM: "rgb(var(--rgb-fg) / var(--alpha-muted))",
  tD: "rgb(var(--rgb-fg) / var(--alpha-dim))",
  bdr: "rgb(var(--rgb-accent) / 0.06)",
} as const;

/**
 * The content types the calendar API sends (`CalendarItemResponse.content_type`
 * in the OpenAPI schema) and the calendar type each one is shown as. Any other
 * value falls back to "management".
 */
export const CALENDAR_API_CONTENT_TYPES = {
  blog_post: "blog",
  carousel: "carousel",
} as const satisfies Readonly<Record<string, CalendarContentType>>;

export const CALENDAR_CONTENT_META: Record<
  CalendarContentType,
  { c: string; d: string }
> = {
  carousel: { c: CALENDAR_COLORS.cyan, d: CALENDAR_COLORS.cD },
  blog: { c: CALENDAR_COLORS.teal, d: "rgb(var(--rgb-teal) / 0.12)" },
  meeting: { c: CALENDAR_COLORS.amber, d: CALENDAR_COLORS.aD },
  management: { c: CALENDAR_COLORS.purple, d: CALENDAR_COLORS.pD },
};

export const CALENDAR_STATUS_META: Record<
  CalendarStatusType,
  { c: string; b: string }
> = {
  published: { c: "#27ae60", b: "rgba(46,204,113,0.15)" },
  approved: {
    c: CALENDAR_COLORS.cyan,
    b: "rgb(var(--rgb-accent) / 0.15)",
  },
  in_progress: {
    c: CALENDAR_COLORS.cyan,
    b: "rgb(var(--rgb-accent) / 0.15)",
  },
  awaiting_human: {
    c: "#ec3768",
    b: "rgba(236,56,153,0.15)",
  },
};

/** Legend entries; `key` is the label under `workflow.calendar.legend`. */
export const CALENDAR_LEGEND = [
  { key: "carousel", c: CALENDAR_COLORS.cyan },
  { key: "blogPost", c: CALENDAR_COLORS.teal },
  { key: "draft", c: CALENDAR_COLORS.magenta },
  { key: "meeting", c: CALENDAR_COLORS.amber },
  { key: "review", c: CALENDAR_COLORS.purple },
  { key: "published", c: CALENDAR_COLORS.green },
] as const;

/** Calendar views in toolbar order; the first one is the default. */
export const CALENDAR_VIEWS: readonly CalendarView[] = ["month", "week", "day"];

export const CALENDAR_DEFAULT_VIEW: CalendarView = "month";

/** URL search params that hold the toolbar state (`?view=week&date=2026-10-21`). */
export const CALENDAR_VIEW_PARAM = "view";
export const CALENDAR_DATE_PARAM = "date";

/** Intl format of the week-view title range (en "Oct 18 – 24, 2026"). */
export const CALENDAR_WEEK_TITLE_FORMAT: Intl.DateTimeFormatOptions = {
  month: "short",
  day: "numeric",
  year: "numeric",
};

/** Intl format of the day-view title (en "Wednesday, October 21, 2026"). */
export const CALENDAR_DAY_TITLE_FORMAT: Intl.DateTimeFormatOptions = {
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
};

/** Intl format of a week-view column date (pt "21 de out.", en "Oct 21"). */
export const CALENDAR_COLUMN_DATE_FORMAT: Intl.DateTimeFormatOptions = {
  day: "numeric",
  month: "short",
};

/** Matches a date-only `yyyy-MM-dd` value (no time of day, no offset). */
export const CALENDAR_DATE_ONLY_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

/** Grid week starts on Sunday (the weekday headers start there too). */
export const CALENDAR_WEEK_STARTS_ON = 0 as const;

/** date-fns format token for a cell's `yyyy-MM-dd` key (length-significant). */
export const CALENDAR_ISO_DAY_FORMAT = "yyyy-MM-dd";

/** Intl format of the viewed month title (pt "Junho de 2026", en "June 2026"). */
export const CALENDAR_TITLE_FORMAT: Intl.DateTimeFormatOptions = {
  month: "long",
  year: "numeric",
};

/** Intl format of a per-event date label (pt "10 de jun.", en "Jun 10"). */
export const CALENDAR_EVENT_DAY_FORMAT: Intl.DateTimeFormatOptions = {
  month: "short",
  day: "numeric",
};

/** Intl format of a weekday column header (pt "dom.", en "Sun"). */
export const CALENDAR_WEEKDAY_FORMAT: Intl.DateTimeFormatOptions = {
  weekday: "short",
};

export const CALENDAR_BTN_GHOST: CSSProperties = {
  display: "inline-flex",
  alignItems: "center",
  gap: 8,
  padding: "6px 12px",
  borderRadius: 6,
  fontSize: 12,
  fontWeight: 600,
  lineHeight: 1,
  cursor: "pointer",
  border: "1px solid rgb(var(--rgb-accent) / 0.25)",
  background: "transparent",
  color: CALENDAR_COLORS.cyan,
  fontFamily: "inherit",
};

export const CALENDAR_FLEX_CENTER: CSSProperties = {
  display: "flex",
  alignItems: "center",
};

export const CALENDAR_MONO_FONT = "var(--font-code)";

export const CALENDAR_RESPONSIVE_STYLE =
  '@media(max-width:768px){div[role="cell"]{min-height:60px!important;padding:4px!important}div[role="cell"]>div:first-child{font-size:11px!important}}';
