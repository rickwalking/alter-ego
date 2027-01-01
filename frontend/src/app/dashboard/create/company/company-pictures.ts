import {
  IMAGE_MODELS,
  IMAGE_PRESETS,
  IMAGE_STYLES,
  POV_EDITORIAL_PRESET,
} from "@/constants/create";
import type { SlideDesign } from "@/constants/slide-designs";
import type { CarouselCreateRequest } from "@/schemas/carousel";

/** The styles a company chooses from: one preset is made for the owner's own photo. */
export const COMPANY_PICTURE_STYLES = IMAGE_PRESETS.filter(
  (preset) => preset.value !== POV_EDITORIAL_PRESET,
).map(({ style }) => style);

export type CompanyPictureStyle = (typeof COMPANY_PICTURE_STYLES)[number];

/** No generated pictures: the design draws the slides, as it always did. */
export const NO_PICTURES = "";

export type CompanyPictures = CompanyPictureStyle | typeof NO_PICTURES;

/** The designs that draw every slide themselves. */
const SCENE_DESIGNS: ReadonlySet<SlideDesign> = new Set<SlideDesign>([
  "o_vale_acende",
  "a_rua_abre",
  "eco",
]);

/** Whether the slides of `design` have a place for a generated picture. */
export function takesPictures(design: SlideDesign): boolean {
  return !SCENE_DESIGNS.has(design);
}

/** What the create request says about pictures; nothing new without a style. */
export function picturesRequest(
  pictures: CompanyPictures,
  design: SlideDesign,
): Pick<CarouselCreateRequest, "image_model" | "image_style" | "pictures"> {
  if (pictures === NO_PICTURES || !takesPictures(design)) {
    return {
      image_model: IMAGE_MODELS.OPENAI,
      image_style: IMAGE_STYLES.FLAT_EDITORIAL,
    };
  }
  return {
    image_model: IMAGE_MODELS.OPENAI,
    image_style: pictures,
    pictures: "generated",
  };
}
