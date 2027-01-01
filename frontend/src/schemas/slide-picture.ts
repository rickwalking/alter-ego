import { z } from "zod";
import { photoCreditSchema } from "./slide-look";

const pictureChoiceSchema = z.object({
  /** The carousel it belongs to; null for a photo of the person. */
  carousel_id: z.string().nullable(),
  name: z.string(),
  /** An address that holds a small picture. */
  small: z.string(),
});

const pictureGroupSchema = z.object({
  title: z.string().nullable(),
  pictures: z.array(pictureChoiceSchema),
});

/** `GET /api/carousels/{id}/editor/picture-choices`. */
export const pictureChoicesSchema = z.object({
  groups: z.array(pictureGroupSchema),
  next_offset: z.number().nullable(),
});

/** `POST /api/carousels/{id}/editor/picture-choices`, its `/upload`, and `/photos`. */
export const keptPictureSchema = z.object({
  picture: z.string(),
  credit: photoCreditSchema.nullable().default(null),
  /** An address that holds a small one, for a carousel that does not exist yet. */
  small: z.string().optional(),
});

const foundPhotoSchema = z.object({
  /** The library it is from. */
  source: z.string(),
  /** What its library calls it, to ask for it again. */
  title: z.string(),
  name: z.string(),
  small: z.string(),
  /** Tells the same photo again when another library has it too. */
  print: z.string(),
  credit: photoCreditSchema,
});

/** `GET /api/carousels/{id}/editor/photos`. */
export const foundPhotosSchema = z.object({
  photos: z.array(foundPhotoSchema),
  /** Where each library goes on; null when none has more. */
  after: z.string().nullable(),
  /** The libraries to choose from. */
  sources: z.array(z.string()),
  /** Those that gave nothing this time, and the code that says why. */
  silent: z.array(z.object({ source: z.string(), why: z.string() })),
  /** A person first says that they know about the rights of whoever is on it. */
  asks_for_rights: z.boolean(),
});

const pictureRequestSchema = z.object({
  id: z.string(),
  slide_index: z.number(),
  state: z.enum(["reading", "drawing", "ready", "question", "failed"]),
  wish: z.string(),
  style: z.string(),
  /** What was not done, or a question back, in the words of the designer. */
  said: z.string(),
  /** What went wrong, by its code. */
  problem: z.string().nullable(),
  /** The new picture, as the look of a slide names it. */
  picture: z.string().nullable(),
  small: z.string().nullable(),
});

/** `GET` and `POST /api/carousels/{id}/editor/picture-requests`. */
export const pictureRequestsSchema = z.object({
  /** The newest request of each slide. */
  requests: z.array(pictureRequestSchema),
  left: z.number(),
  /** The style of the carousel's own pictures. */
  style: z.string(),
});

export type PictureRequest = z.infer<typeof pictureRequestSchema>;
export type PictureRequests = z.infer<typeof pictureRequestsSchema>;
export type PictureChoice = z.infer<typeof pictureChoiceSchema>;
export type PictureGroup = z.infer<typeof pictureGroupSchema>;
export type PictureChoices = z.infer<typeof pictureChoicesSchema>;
export type FoundPhoto = z.infer<typeof foundPhotoSchema>;
export type FoundPhotos = z.infer<typeof foundPhotosSchema>;
export type KeptPicture = z.infer<typeof keptPictureSchema>;
