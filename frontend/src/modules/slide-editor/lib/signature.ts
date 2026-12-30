import type { SlideSignature } from "@/schemas/slide-look";
import type { SlideEditorState } from "@/schemas/slide-editor";
import type { WrittenPart } from "../types-signature";
import { slideAt } from "./slides";

/** What a signature says when it shows no photo at all. */
export const NO_PHOTO = "none";
const CLOSING_TYPE = "cta";
export const LONGEST: Record<WrittenPart, number> = {
  name: 60,
  handle: 31,
  website: 80,
};
const NOT_ALLOWED: Record<WrittenPart, RegExp> = {
  name: /[\n\r]/g,
  handle: /[^\w.@-]/g,
  website: /[\s<>"']/g,
};

export const NOT_SIGNED: SlideSignature = {
  name: null,
  handle: null,
  website: null,
  photo: null,
};

/** The text without what the part cannot have. */
export function cleaned(part: WrittenPart, value: string): string {
  return value.replaceAll(NOT_ALLOWED[part], "").slice(0, LONGEST[part]);
}

/** The signature with some parts changed; null when nothing is written on it. */
export function withSignature(
  signature: SlideSignature | null,
  change: Partial<SlideSignature>,
): SlideSignature | null {
  const next = { ...(signature ?? NOT_SIGNED), ...change };
  return Object.values(next).every((part) => part === null) ? null : next;
}

/** Whether the slide is the one that says who made the carousel. */
export function isSigned(server: SlideEditorState, index: number): boolean {
  return slideAt(server.slides, index)?.slide_type === CLOSING_TYPE;
}
