import { useCallback } from "react";
import { useTranslations } from "next-intl";
import {
  EMPHASIS_TAG_EXAMPLE,
  FIELD_ERROR_LIMIT_CODES,
  FIELD_ERROR_MESSAGE_CODES,
} from "@/modules/editorial/workspace/constants";
import {
  fieldPlace,
  violationLimit,
  type FieldPlace,
} from "@/modules/editorial/workspace/lib/presentation-review-utils";
import type { SlideValidationViolation } from "@/modules/editorial/workspace/types-ai";

const FIELD_LABEL_KEYS: Readonly<Record<string, string>> = {
  heading: "fields.heading",
  body: "fields.body",
  title: "fields.title",
  icon_name: "fields.icon",
  closing_line: "fields.closingLine",
  features: "fields.points",
  summary_points: "fields.points",
  actions: "fields.points",
};

const ITEM_BODY = "body";

const PLACE_KEYS: Readonly<Record<string, string>> = {
  pt: "places.pt",
  en: "places.en",
};

/**
 * A text that only one language has, by the language it is missing in. The
 * violation's own language comes first: `translation_missing` is used for both.
 */
const MISSING_IN: Readonly<Record<string, string>> = {
  translation_missing: "en",
  portuguese_missing: "pt",
};

/**
 * A violation's human pt/en message. Known codes are translated (the
 * length codes with the backend ``max N`` limit); any other code, or a length
 * code whose limit is missing, falls back to the backend message.
 */
export function useFieldErrorMessage(): (
  violation: SlideValidationViolation,
) => string {
  const t = useTranslations("editorialWorkflow.review.fieldErrors");
  return useCallback(
    (violation: SlideValidationViolation): string => {
      if (!FIELD_ERROR_MESSAGE_CODES.has(violation.code)) {
        return violation.message;
      }
      const limit = violationLimit(violation);
      if (FIELD_ERROR_LIMIT_CODES.has(violation.code) && limit === null) {
        return violation.message;
      }
      return t(`codes.${violation.code}`, {
        limit: limit ?? 0,
        tag: EMPHASIS_TAG_EXAMPLE,
      });
    },
    [t],
  );
}

type Translate = ReturnType<typeof useTranslations>;

/** "título do item 2": a name the reader knows; the path itself is never shown. */
function fieldName(
  t: Translate,
  { field, item, added }: Readonly<FieldPlace>,
): string {
  if (item === null) {
    return t(FIELD_LABEL_KEYS[field] ?? "fields.text");
  }
  if (added) {
    return t("fields.added", { index: item + 1 });
  }
  const key = field === ITEM_BODY ? undefined : FIELD_LABEL_KEYS[field];
  return t("fields.item", {
    index: item + 1,
    field: t(key ?? "fields.text"),
  });
}

/** "texto principal em inglês"; empty when it is not about one text. */
function placeName(
  t: Translate,
  violation: SlideValidationViolation,
  language: string,
): string {
  const place = fieldPlace(violation);
  const inLanguage = PLACE_KEYS[language];
  if (!inLanguage) {
    return place.field ? fieldName(t, place) : "";
  }
  return t(inLanguage, { place: fieldName(t, place) });
}

function capitalized(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** A whole sentence for a list: which text it is about and what is wrong with it. */
export function useViolationSentence(): (
  violation: SlideValidationViolation,
) => string {
  const t = useTranslations("editorialWorkflow.review.fieldErrors");
  const message = useFieldErrorMessage();
  return useCallback(
    (violation: SlideValidationViolation): string => {
      const own = violation.locale ?? "";
      const missingIn = MISSING_IN[violation.code];
      if (missingIn) {
        const language = own in PLACE_KEYS ? own : missingIn;
        return t("missing", { place: placeName(t, violation, language) });
      }
      const place = placeName(t, violation, own);
      return [capitalized(place), message(violation)]
        .filter(Boolean)
        .join(": ");
    },
    [t, message],
  );
}
