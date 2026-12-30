import {
  CONTENT_MODES,
  DEFAULT_CTA_GOAL,
  DEFAULT_IMAGE_PRESET,
  PHOTO_EDITORIAL_PRESET,
  POV_EDITORIAL_PRESET,
  POV_SLIDE_COUNT_DEFAULT,
  type ContentMode,
  type CtaGoal,
} from "@/constants/create";
import { STUDIO_DESIGN, type SlideDesign } from "@/constants/slide-designs";
import type { CarouselCreateRequest } from "@/schemas/carousel";

/** What slide 1 of a Ponto de Vista carousel starts with. */
export const COVER_SOURCES = {
  PHOTO: "photo",
  SAVED: "saved",
  NEW: "new",
} as const;

export type CoverSource = (typeof COVER_SOURCES)[keyof typeof COVER_SOURCES];

export interface CreateCarouselFormState {
  topic: string;
  audience: string;
  niche: string;
  theme: CarouselCreateRequest["theme"];
  imagePreset: string;
  /** A design family, or "" for the studio design. */
  visualTemplate: SlideDesign;
  /** Index into the Radar IA templates, or the POV templates in POV mode. */
  selectedTemplate: number;
  /** Optional image-guidance text (scene/backdrop, max 500 chars). */
  customVisualDetails: string;
  /** Radar IA (default) or Ponto de Vista. */
  contentMode: ContentMode;
  /** POV: the owner's thesis (required in POV, max 280). */
  povThesis: string;
  /** POV: optional real experience that proves the thesis (max 500). */
  povPersonalProof: string;
  /** POV: 8, 9 or 10 slides. */
  slideCount: number;
  ctaGoal: CtaGoal;
  /** Persona id, or "" for none. */
  personaId: string;
  /** POV slide-1 photo (creator asset id), or "" for none. */
  hookAssetId: string;
  /** POV: the photo alone, a saved cover, or a new one. */
  coverSource: CoverSource;
  /** The saved cover for slide 1, or "" for none. */
  savedCoverId: string;
  /** The description of a new cover (also shown to shoot a new photo). */
  coverPrompt: string;
  /** The owner's yes to sending the description and photo for a new cover. */
  coverConsent: boolean;
  /** Quality rubric id, "none" for the policy alone, "" for the server default. */
  rubricId: string;
}

export const INITIAL_CREATE_FORM_STATE: CreateCarouselFormState = {
  topic: "",
  audience: "",
  niche: "",
  theme: "auto",
  imagePreset: DEFAULT_IMAGE_PRESET,
  visualTemplate: STUDIO_DESIGN,
  selectedTemplate: 0,
  customVisualDetails: "",
  contentMode: CONTENT_MODES.NEWS_ANALYSIS,
  povThesis: "",
  povPersonalProof: "",
  slideCount: POV_SLIDE_COUNT_DEFAULT,
  ctaGoal: DEFAULT_CTA_GOAL,
  personaId: "",
  hookAssetId: "",
  coverSource: COVER_SOURCES.PHOTO,
  savedCoverId: "",
  coverPrompt: "",
  coverConsent: false,
  rubricId: "",
};

/** The POV family (thesis, slide-1 photo, 8-10 slides). */
export function isPovMode(mode: ContentMode): boolean {
  return mode === CONTENT_MODES.POV || mode === CONTENT_MODES.POV_NEWS;
}

/** True in a POV-family mode: the wizard shows the POV inputs. */
export function isPovForm(form: CreateCarouselFormState): boolean {
  return isPovMode(form.contentMode);
}

/** The carousel starts with a new cover, asked for once it is created. */
export function wantsNewCover(form: CreateCarouselFormState): boolean {
  return isPovForm(form) && form.coverSource === COVER_SOURCES.NEW;
}

/**
 * The photo section shows unless a saved cover takes its place; without any
 * photo it stays, as the API needs one under every cover.
 */
export function showsPhotoSection(form: CreateCarouselFormState): boolean {
  return form.coverSource !== COVER_SOURCES.SAVED || !form.hookAssetId;
}

/**
 * "POV: News" uses the news-analysis structure, so
 * the backend ignores the POV format; the wizard hides the format picker.
 */
export function showsFormatPicker(form: CreateCarouselFormState): boolean {
  return form.contentMode !== CONTENT_MODES.POV_NEWS;
}

/**
 * The Radar template only arranges the studio design, so it goes away with a
 * design family. A POV format also shapes the texts, so it stays.
 */
export function showsTemplatePicker(form: CreateCarouselFormState): boolean {
  if (!showsFormatPicker(form)) {
    return false;
  }
  return isPovForm(form) || form.visualTemplate === STUDIO_DESIGN;
}

/** The image preset that goes with a design and a mode. */
export function usualImagePreset(
  mode: ContentMode,
  design: SlideDesign,
): string {
  if (design !== STUDIO_DESIGN) {
    return PHOTO_EDITORIAL_PRESET;
  }
  return isPovMode(mode) ? POV_EDITORIAL_PRESET : DEFAULT_IMAGE_PRESET;
}
