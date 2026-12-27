import { z } from "zod";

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

/** `POST /api/carousels/{id}/editor/picture-choices` and its `/upload`. */
export const keptPictureSchema = z.object({ picture: z.string() });

export type PictureChoice = z.infer<typeof pictureChoiceSchema>;
export type PictureGroup = z.infer<typeof pictureGroupSchema>;
export type PictureChoices = z.infer<typeof pictureChoicesSchema>;
export type KeptPicture = z.infer<typeof keptPictureSchema>;
