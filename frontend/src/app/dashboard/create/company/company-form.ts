import { fallbackNiche } from "@/app/dashboard/create/helpers";
import { STUDIO_DESIGN, type SlideDesign } from "@/constants/slide-designs";
import type { BusinessProfile } from "@/schemas/business-profile";
import type { CarouselCreateRequest } from "@/schemas/carousel";
import {
  coverRequest,
  isCoverReady,
  USUAL_COVER,
  type CompanyCover,
} from "./company-cover";
import {
  NO_PICTURES,
  picturesRequest,
  type CompanyPictures,
} from "./company-pictures";

const AUTO_THEME = "auto";

/** The rubric every carousel of the company starts with. */
export const STUDIO_RUBRIC = "";

/** The formats this form can create: the others need inputs it does not ask for. */
const FORM_MODES = ["educational", "news_analysis", "curiosities"] as const;

export type CompanyMode = (typeof FORM_MODES)[number];

export interface CompanyForm {
  topic: string;
  audience: string;
  mode: CompanyMode | undefined;
  /** Empty for the company's usual design. */
  design: SlideDesign;
  /** Empty for the design's own drawings. */
  pictures: CompanyPictures;
  cover: CompanyCover;
  /** The id of one of the company's own; empty for the studio's. */
  rubric: string;
  /** Whether the company's documents are sources, when it has any. */
  documents: boolean;
}

/** The formats the profile offers, in the profile's order. */
export function companyModes(profile: BusinessProfile): CompanyMode[] {
  return profile.modes.filter((mode): mode is CompanyMode =>
    FORM_MODES.some((known) => known === mode),
  );
}

/** An empty topic, and everything else as the profile says. */
export function initialCompanyForm(profile: BusinessProfile): CompanyForm {
  const modes = companyModes(profile);
  return {
    topic: "",
    audience: profile.audience ?? "",
    mode: modes.find((mode) => mode === profile.default_mode) ?? modes[0],
    design: STUDIO_DESIGN,
    pictures: NO_PICTURES,
    cover: USUAL_COVER,
    rubric: STUDIO_RUBRIC,
    documents: true,
  };
}

export function canCreate(form: CompanyForm): boolean {
  return (
    form.mode !== undefined &&
    form.topic.trim() !== "" &&
    form.audience.trim() !== "" &&
    isCoverReady(form.cover)
  );
}

/**
 * The create request. It names no persona, a rubric only when one of the company's
 * own is chosen, and the documents only when they are turned off: the server then
 * does what the company started with.
 */
export function companyCreateRequest(form: CompanyForm): CarouselCreateRequest {
  return {
    topic: form.topic.trim(),
    audience: form.audience.trim(),
    niche: fallbackNiche(form.topic),
    theme: AUTO_THEME,
    ...picturesRequest(form.pictures, form.design),
    ...coverRequest(form.cover),
    content_mode: form.mode,
    ...(form.rubric !== STUDIO_RUBRIC && { rubric_id: form.rubric }),
    ...(!form.documents && { company_documents: false }),
    ...(form.design !== STUDIO_DESIGN && { visual_template: form.design }),
  };
}
