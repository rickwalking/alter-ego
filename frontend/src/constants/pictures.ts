/** The widths the backend makes small copies in; any other is refused. */
export const PICTURE_WIDTHS = {
  /** A thumbnail, up to 132 px wide on a sharp screen. */
  THUMB: 264,
  /** A card in a list. */
  CARD: 640,
} as const;

export type PictureWidth = (typeof PICTURE_WIDTHS)[keyof typeof PICTURE_WIDTHS];

export const PICTURE_QUERY = {
  LANGUAGE: "lang",
  VERSION: "v",
  WIDTH: "w",
} as const;
