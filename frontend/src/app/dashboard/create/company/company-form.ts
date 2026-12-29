import { fallbackNiche } from "@/app/dashboard/create/helpers";
import { IMAGE_MODELS, IMAGE_STYLES } from "@/constants/create";
import { STUDIO_DESIGN, type SlideDesign } from "@/constants/slide-designs";
import type { BusinessProfile } from "@/schemas/business-profile";
import type { CarouselCreateRequest } from "@/schemas/carousel";

const AUTO_THEME = "auto";

/** The formats this form can create: the others need inputs it does not ask for. */
const FORM_MODES = ["educational", "news_analysis", "curiosities"] as const;

export type CompanyMode = (typeof FORM_MODES)[number];

export interface CompanyForm {
  topic: string;
  audience: string;
  mode: CompanyMode | undefined;
  /** Empty for the company's usual design. */
  design: SlideDesign;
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
  };
}

export function canCreate(form: CompanyForm): boolean {
  return (
    form.mode !== undefined &&
    form.topic.trim() !== "" &&
    form.audience.trim() !== ""
  );
}

/**
 * The create request. It names no persona or rubric: the server then uses the
 * company's own.
 */
export function companyCreateRequest(form: CompanyForm): CarouselCreateRequest {
  return {
    topic: form.topic.trim(),
    audience: form.audience.trim(),
    niche: fallbackNiche(form.topic),
    theme: AUTO_THEME,
    image_model: IMAGE_MODELS.OPENAI,
    image_style: IMAGE_STYLES.FLAT_EDITORIAL,
    content_mode: form.mode,
    ...(form.design !== STUDIO_DESIGN && { visual_template: form.design }),
  };
}
