import type { SlideIssue } from "@/schemas/slide-editor";
import { POINTS_MISSING } from "../constants";
import type { SlideEditing } from "../types";

type Checked = Pick<SlideEditing, "server" | "refused">;

const nameOf = ({ code, locale, field }: SlideIssue): string =>
  [code, POINTS_MISSING.has(code) ? null : locale, field].join(" ");

/** The same finding in two languages is one to fix, in both. */
function joined(known: SlideIssue | undefined, issue: SlideIssue): SlideIssue {
  if (!known) {
    return issue;
  }
  return known.locale === issue.locale ? known : { ...known, locale: null };
}

/** What was found on a slide: when it was refused, and with the last save. */
export function issuesOf(
  checked: Checked,
  slide: number | null,
  unreadable: SlideIssue[] = [],
): SlideIssue[] {
  const found = new Map<string, SlideIssue>();
  for (const issue of [
    ...checked.refused,
    ...checked.server.issues,
    ...unreadable,
  ]) {
    if (issue.slide_index === slide) {
      found.set(nameOf(issue), joined(found.get(nameOf(issue)), issue));
    }
  }
  return [...found.values()];
}

/** How many findings keep a slide from being approved. */
export function toFix(checked: Checked, slide: number): number {
  return issuesOf(checked, slide).filter((issue) => issue.blocking).length;
}

const EXCERPT =
  /^Generic: "([\s\S]+)"\. |^(?:Not allowed, or not in the source|On your list of banned phrases|Left in Portuguese): ([\s\S]+)$/;

/** The words a finding is about, in quotes; empty when it names none. */
export function excerptOf({ message }: SlideIssue): string {
  const found = EXCERPT.exec(message);
  const words = found?.[1] ?? found?.[2];
  return words ? `“${words}”` : "";
}
