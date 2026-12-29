import { z } from "zod";

/** Who took a photo of others, how it may be used, and the page that says so. */
export const photoCreditSchema = z.object({
  author: z.string(),
  licence: z.string(),
  page: z.string(),
});

const backdropSchema = z.object({
  source: z.enum(["picture", "gradient", "flat"]),
  /** One a person chose in the place of the slide's own. */
  picture: z.string().nullable().default(null),
  credit: photoCreditSchema.nullable().default(null),
  color: z.string(),
  color_to: z.string(),
  angle: z.number(),
  focus_x: z.number().nullable().default(null),
  focus_y: z.number().nullable().default(null),
  zoom: z.number(),
  brightness: z.number(),
  contrast: z.number(),
  saturation: z.number(),
  blur: z.number(),
  effect: z.enum(["none", "dots"]),
});

const shadeSchema = z.object({
  color: z.string(),
  strength: z.number(),
  angle: z.number(),
  start: z.number(),
  end: z.number(),
});

const labelSchema = z.object({
  pt: z.string(),
  en: z.string(),
  color: z.string(),
});

const colorsSchema = z.object({
  text: z.string().nullable().default(null),
  accent: z.string().nullable().default(null),
  boxes: z.string().nullable().default(null),
  /** Only where a slide has no picture behind it. */
  ground: z.string().nullable().default(null),
});

const textStyleSchema = z.object({
  family: z.string().nullable().default(null),
  weight: z.number().nullable().default(null),
  italic: z.boolean().nullable().default(null),
  color: z.string().nullable().default(null),
  align: z.enum(["left", "center", "right"]).nullable().default(null),
});

const wordStyleSchema = z.object({
  words: z.string(),
  nth: z.number(),
  bold: z.boolean().nullable().default(null),
  italic: z.boolean().nullable().default(null),
  color: z.string().nullable().default(null),
});

/** How far a part is from where the template puts it, in pixels of the file. */
const moveSchema = z.object({ x: z.number(), y: z.number() });

/** The colours of one item, in the place of those of the whole slide. */
const partColorsSchema = z.object({
  accent: z.string().nullable().default(null),
  boxes: z.string().nullable().default(null),
});

/** Who signs the last slide: null is the author's own, an empty text is left out. */
const signatureSchema = z.object({
  name: z.string().nullable().default(null),
  handle: z.string().nullable().default(null),
  website: z.string().nullable().default(null),
  /** A chosen picture, or "none" for no photo. */
  photo: z.string().nullable().default(null),
});

/** What a person changed about a slide's background and type; a null is the template's. */
export const slideLookSchema = z.object({
  version: z.literal(1).default(1),
  backdrop: backdropSchema.nullable().default(null),
  shade: shadeSchema.nullable().default(null),
  label: labelSchema.nullable().default(null),
  colors: colorsSchema.nullable().default(null),
  texts: z
    .record(z.string(), z.record(z.string(), textStyleSchema))
    .default({}),
  words: z
    .record(z.string(), z.record(z.string(), z.array(wordStyleSchema)))
    .default({}),
  /** By part: a text, a whole point, the label or the drawing. */
  moves: z.record(z.string(), moveSchema).default({}),
  /** By item of a list: its icon and its box. */
  parts: z.record(z.string(), partColorsSchema).default({}),
  signature: signatureSchema.nullable().default(null),
});

export type SlideLook = z.infer<typeof slideLookSchema>;
export type Backdrop = z.infer<typeof backdropSchema>;
export type Shade = z.infer<typeof shadeSchema>;
export type SlideLabel = z.infer<typeof labelSchema>;
export type SlideColors = z.infer<typeof colorsSchema>;
export type TextStyle = z.infer<typeof textStyleSchema>;
export type WordStyle = z.infer<typeof wordStyleSchema>;
export type PartColors = z.infer<typeof partColorsSchema>;
export type SlideSignature = z.infer<typeof signatureSchema>;
export type Move = z.infer<typeof moveSchema>;

/** The template's own look. */
export const NO_LOOK: SlideLook = {
  version: 1,
  backdrop: null,
  shade: null,
  label: null,
  colors: null,
  texts: {},
  words: {},
  moves: {},
  parts: {},
  signature: null,
};
