import {
  CREATE_TEMPLATES,
  DEFAULT_IMAGE_PRESET,
  IMAGE_PRESETS,
  POV_TEMPLATES,
  RUBRIC_POLICY_ONLY,
} from "@/constants/create";
import type { CarouselCreateRequest } from "@/schemas/carousel";
import {
  COVER_SOURCES,
  isPovForm,
  showsFormatPicker,
  type CreateCarouselFormState,
} from "@/app/dashboard/create/types";
import { AUTO_THEME_VALUE } from "@/app/dashboard/create/theme-options";

/**
 * An unknown value falls back to the default preset (flat editorial), not to
 * whichever preset happens to be listed first.
 */
function presetFromValue(value: string): { model: string; style: string } {
  const preset = IMAGE_PRESETS.find((p) => p.value === value);
  if (preset) {
    return { model: preset.model, style: preset.style };
  }
  const fallback =
    IMAGE_PRESETS.find((p) => p.value === DEFAULT_IMAGE_PRESET) ??
    IMAGE_PRESETS[0];
  return { model: fallback.model, style: fallback.style };
}

const _TEMPLATE_STRATEGY_FALLBACK = "hero_content";

/** Backend `CarouselCreateRequest.niche` max length (api/schemas/carousel.py). */
export const NICHE_MAX_LENGTH = 200;

/**
 * An empty Brief falls back to the topic, cut at a word
 * boundary to the niche limit (the topic allows 500 characters, niche 200).
 */
export function fallbackNiche(topic: string): string {
  const trimmed = topic.trim();
  if (trimmed.length <= NICHE_MAX_LENGTH) {
    return trimmed;
  }
  const cut = trimmed.slice(0, NICHE_MAX_LENGTH + 1);
  const lastSpace = cut.lastIndexOf(" ");
  const atWord = lastSpace > 0 ? cut.slice(0, lastSpace) : cut;
  return atWord.slice(0, NICHE_MAX_LENGTH).trimEnd();
}

type ContentModeRequest = Pick<
  CarouselCreateRequest,
  | "content_mode"
  | "pov_thesis"
  | "pov_personal_proof"
  | "pov_format"
  | "slide_count"
  | "cta_goal"
  | "hook_asset_id"
  | "saved_cover_id"
>;

/**
 * POV fields only in POV mode (the API rejects them on Radar IA).
 *
 * "POV: News" has no format picker (the backend ignores the format), and the
 * slide-1 photo is required for POV.
 */
function contentModeFields(form: CreateCarouselFormState): ContentModeRequest {
  if (!isPovForm(form)) {
    return { content_mode: form.contentMode, cta_goal: form.ctaGoal };
  }
  const template = POV_TEMPLATES[form.selectedTemplate] ?? POV_TEMPLATES[0];
  return {
    content_mode: form.contentMode,
    pov_thesis: form.povThesis.trim(),
    pov_personal_proof: form.povPersonalProof.trim() || null,
    pov_format: showsFormatPicker(form) ? template.format : undefined,
    slide_count: form.slideCount,
    cta_goal: form.ctaGoal,
    hook_asset_id: form.hookAssetId,
    ...savedCoverField(form),
  };
}

/** The saved cover, only while it is the chosen source. */
function savedCoverField(
  form: CreateCarouselFormState,
): Pick<CarouselCreateRequest, "saved_cover_id"> {
  const chosen = form.coverSource === COVER_SOURCES.SAVED && form.savedCoverId;
  return chosen ? { saved_cover_id: form.savedCoverId } : {};
}

function templateStrategy(form: CreateCarouselFormState): string {
  const templates = isPovForm(form) ? POV_TEMPLATES : CREATE_TEMPLATES;
  return (
    templates[form.selectedTemplate]?.strategy ?? _TEMPLATE_STRATEGY_FALLBACK
  );
}

export function buildCarouselCreateRequest(
  form: CreateCarouselFormState,
): CarouselCreateRequest {
  const presetValue = form.imagePreset || DEFAULT_IMAGE_PRESET;
  const { model, style } = presetFromValue(presetValue);

  return {
    topic: form.topic.trim(),
    audience: form.audience.trim(),
    niche: form.niche.trim() || fallbackNiche(form.topic),
    theme: form.theme || AUTO_THEME_VALUE,
    image_model: model as CarouselCreateRequest["image_model"],
    image_style: style as CarouselCreateRequest["image_style"],
    strategy: templateStrategy(form),
    custom_visual_details: form.customVisualDetails.trim() || null,
    persona_id: form.personaId || null,
    ...designField(form),
    ...rubricField(form.rubricId),
    ...contentModeFields(form),
  };
}

/** The design family, only when one was chosen. */
function designField(
  form: CreateCarouselFormState,
): Pick<CarouselCreateRequest, "visual_template"> {
  return form.visualTemplate ? { visual_template: form.visualTemplate } : {};
}

/**
 * The wizard's rubric choice: an id, ``null`` for the presentation policy
 * alone, or nothing (the server's default carousel rubric).
 */
function rubricField(
  rubricId: string,
): Pick<CarouselCreateRequest, "rubric_id"> {
  if (!rubricId) {
    return {};
  }
  return { rubric_id: rubricId === RUBRIC_POLICY_ONLY ? null : rubricId };
}

/** A new cover needs a description. */
const COVER_PROMPT_MIN_LENGTH = 3;

/** The chosen source has what it needs: a cover, or a description and a yes. */
function coverReady(form: CreateCarouselFormState): boolean {
  if (form.coverSource === COVER_SOURCES.SAVED) {
    return form.savedCoverId.length > 0;
  }
  if (form.coverSource === COVER_SOURCES.NEW) {
    return (
      form.coverConsent &&
      form.coverPrompt.trim().length >= COVER_PROMPT_MIN_LENGTH
    );
  }
  return true;
}

/** The wizard can submit (POV needs a thesis, the photo and its cover). */
export function canSubmitCreateForm(form: CreateCarouselFormState): boolean {
  if (!form.topic.trim() || !form.audience.trim()) {
    return false;
  }
  if (!isPovForm(form)) {
    return true;
  }
  return (
    form.povThesis.trim().length > 0 &&
    form.hookAssetId.length > 0 &&
    coverReady(form)
  );
}
