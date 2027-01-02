import { z } from "zod";
import { CAROUSEL_FILES } from "./carousel";
import { NO_LOOK, slideLookSchema } from "./slide-look";

const byLanguage = <Value extends z.ZodType>(
  value: Value,
): z.ZodRecord<z.ZodString, z.ZodRecord<z.ZodString, Value>> =>
  z.record(z.string(), z.record(z.string(), value));

/** A family to choose, with the weights and the slant it has. */
const slideFontSchema = z.object({
  name: z.string(),
  lightest: z.number(),
  heaviest: z.number(),
  italic: z.boolean(),
  address: z.string(),
});

/** An icon a point can have, as an image. */
const slideIconSchema = z.object({ name: z.string(), drawing: z.string() });

/** The texts, size steps, approval, look and points of one slide. */
const slideWorkSchema = z.object({
  index: z.number(),
  texts: byLanguage(z.string()),
  sizes: byLanguage(z.number()),
  approved: z.boolean(),
  look: slideLookSchema.default(NO_LOOK),
  /** The icon of each point, by list. */
  lists: z.record(z.string(), z.array(z.string())).default({}),
});

const textLimitSchema = z.object({
  max_characters: z.number(),
  max_lines: z.number().nullable(),
  max_words: z.number().nullable(),
  min_words: z.number().nullable(),
});

const editorSlideSchema = slideWorkSchema.extend({
  slide_type: z.string(),
  limits: byLanguage(textLimitSchema),
  /** Its files do not show it like this yet. */
  changed: z.boolean(),
  /** The Portuguese texts that must stay; empty while they may change. */
  published: z.record(z.string(), z.string()),
});

const slideIssueSchema = z.object({
  code: z.string(),
  message: z.string(),
  slide_index: z.number().nullable(),
  locale: z.string().nullable(),
  field: z.string().nullable(),
  blocking: z.boolean(),
});

/** Who signs while nobody wrote anything else; a null site is never drawn. */
const ownSignatureSchema = z.object({
  name: z.string(),
  handle: z.string(),
  website: z.string().nullable(),
  photo: z.boolean(),
});
const NOBODY = { name: "", handle: "", website: null, photo: false };

/** Where the pictures of the slides are, and what holds them. */
const slidePicturesSchema = z.object({
  state: z.enum(["asked", "held", "starting", "making", "ready", "failed"]),
  reason: z.string().nullable(),
  detail: z.string(),
  low_voice: z
    .array(z.object({ slide_index: z.number(), score: z.number() }))
    .default([]),
});

/** `GET` and `PUT /api/carousels/{id}/editor`. */
export const slideEditorSchema = z.object({
  revision: z.number(),
  based_on: z.string(),
  saved_at: z.string().nullable(),
  title: z.string(),
  stage: z.enum(["review", "pictures", "finished"]),
  languages: z.array(z.string()),
  running: z.boolean(),
  pictures: slidePicturesSchema.nullable().default(null),
  changed: z.boolean(),
  files_pending: z.boolean(),
  files: z.enum(CAROUSEL_FILES).nullable(),
  texts_final: z.boolean(),
  /** The files made next do not change the post that is there. */
  on_instagram: z.boolean(),
  fonts: z.array(slideFontSchema),
  icons: z.array(slideIconSchema).default([]),
  signature: ownSignatureSchema.default(NOBODY),
  slides: z.array(editorSlideSchema),
  issues: z.array(slideIssueSchema),
});

/** `GET /api/carousels/{id}/editor/slides/{number}/readability/{language}`. */
export const slideIssuesSchema = z.array(slideIssueSchema);

/** `GET /api/carousels/{id}/editor/drawing/{language}`. */
export const slideDrawingSchema = z.object({
  revision: z.number(),
  page: z.string(),
  slide_selector: z.string(),
  page_width: z.number(),
  page_height: z.number(),
  without_picture: z.array(z.number()).default([]),
  without_own_picture: z.array(z.number()).default([]),
  backgrounds: z.boolean().default(true),
  /** The colours of the template. */
  palette: z.array(z.string()).default([]),
});

const slideVersionSchema = z.object({
  number: z.number(),
  kind: z.enum(["start", "edit", "finish"]),
  saved_at: z.string(),
  saved_by: z.string().nullable(),
});

/** `GET /api/carousels/{id}/editor/versions`. */
export const slideVersionsSchema = z.array(slideVersionSchema);

/** `GET /api/carousels/{id}/editor/versions/{number}`. */
export const slideVersionSlidesSchema = slideVersionSchema.extend({
  slides: z.array(slideWorkSchema),
});

/** `POST /api/carousels/{id}/editor/finish`. */
export const finishSlidesSchema = z.object({
  outcome: z.enum(["files_made", "approval_needed", "review_continues"]),
});

/** `POST /api/carousels/{id}/editor/pictures`. */
export const startPicturesSchema = z.object({
  outcome: z.enum(["started", "checking_voice"]),
});

/** `POST /api/carousels/{id}/editor/reword`. */
export const slideSuggestionSchema = z.object({
  before: z.string(),
  after: z.string(),
  text: z.string(),
  /** The same change in the other language; null when that text stays as it is. */
  other: z
    .object({
      language: z.string(),
      before: z.string(),
      after: z.string(),
      text: z.string(),
    })
    .nullable()
    .default(null),
});

/** The `detail` of a refused request. */
export const slideRefusalSchema = z.object({
  code: z.string(),
  slide_index: z.number().nullable(),
  issues: z.array(slideIssueSchema),
});

export type SlideFont = z.infer<typeof slideFontSchema>;
export type SlideIcon = z.infer<typeof slideIconSchema>;
export type SlidePictures = z.infer<typeof slidePicturesSchema>;
export type StartPictures = z.infer<typeof startPicturesSchema>;
export type SlideWork = z.infer<typeof slideWorkSchema>;
export type SlideIssue = z.infer<typeof slideIssueSchema>;
export type SlideEditorState = z.infer<typeof slideEditorSchema>;
export type SlideDrawing = z.infer<typeof slideDrawingSchema>;
export type SlideVersion = z.infer<typeof slideVersionSchema>;
export type SlideVersionSlides = z.infer<typeof slideVersionSlidesSchema>;
export type FinishSlides = z.infer<typeof finishSlidesSchema>;
export type SlideSuggestion = z.infer<typeof slideSuggestionSchema>;
export type SlideRefusal = z.infer<typeof slideRefusalSchema>;
