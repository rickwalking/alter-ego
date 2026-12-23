/**
 * Slides a person rewrote on a company's carousel: their voice score does not
 * hold the approval.
 *
 * Mirrors the backend's `claims_approval.py`: the judge reads the Portuguese
 * text, so only a change of its words counts, not new bold, spacing or English.
 */

import type { LocalizedSlideReview } from "@/modules/publishing";

const PERSON_TEXT_KEY = "person_text_sha256";
const EMPHASIS_MARK = "**";
const ITEM_LIST_KEYS = ["features", "summary_points", "actions"] as const;

function text(source: unknown, key: string): string {
  const value =
    source !== null && typeof source === "object"
      ? (source as Record<string, unknown>)[key]
      : undefined;
  return typeof value === "string" ? value : "";
}

function portugueseWords(slide: LocalizedSlideReview): string {
  const copy: Record<string, unknown> = { ...slide.presentation_pt };
  const items = ITEM_LIST_KEYS.flatMap((key) => {
    const list: unknown = copy[key];
    return Array.isArray(list) ? (list as unknown[]) : [];
  });
  return [
    text(copy, "heading"),
    text(copy, "body"),
    ...items.flatMap((item) => [text(item, "title"), text(item, "body")]),
    text(copy, "tldr_strip"),
  ]
    .join(" ")
    .split(EMPHASIS_MARK)
    .join("")
    .split(/\s+/)
    .filter(Boolean)
    .join(" ");
}

/** The numbers of the slides whose Portuguese words changed. */
export function rewrittenSlides(
  original: LocalizedSlideReview[],
  edited: LocalizedSlideReview[],
): ReadonlySet<number> {
  const before = new Map(
    original.map((slide) => [slide.slide_index, portugueseWords(slide)]),
  );
  return new Set(
    edited
      .filter(
        (slide) => before.get(slide.slide_index) !== portugueseWords(slide),
      )
      .map((slide) => slide.slide_index),
  );
}

/** Whether the server marked this score entry's slide as a person's text. */
export function isPersonText(entry: unknown): boolean {
  return text(entry, PERSON_TEXT_KEY) !== "";
}
