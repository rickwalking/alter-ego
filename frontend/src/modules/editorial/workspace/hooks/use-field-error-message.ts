import { useCallback } from "react";
import { useTranslations } from "next-intl";
import {
  EMPHASIS_TAG_EXAMPLE,
  FIELD_ERROR_LIMIT_CODES,
  FIELD_ERROR_MESSAGE_CODES,
} from "@/modules/editorial/workspace/constants";
import { violationLimit } from "@/modules/editorial/workspace/lib/presentation-review-utils";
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

const ADDED_TEXTS = "added";
/** An item inside a list of the slide: ``summary_points[1].title``. */
const ITEM_PATH = /^(\w+)\[(\d+)\]\.(\w+)$/;

interface FieldPlace {
  field: string;
  /** Its place in a list, counted from 0; null outside of one. */
  item: number | null;
  added: boolean;
}

function fieldPlace(violation: SlideValidationViolation): FieldPlace {
  const { item_field: itemField, item_index: itemIndex } = violation;
  const path = violation.field ?? "";
  const inList = ITEM_PATH.exec(path);
  if (inList) {
    const [, list, index, field = path] = inList;
    return { field, item: Number(index), added: list === ADDED_TEXTS };
  }
  return { field: itemField ?? path, item: itemIndex ?? null, added: false };
}

const LOCALE_LABEL_KEYS: Readonly<Record<string, string>> = {
  pt: "locales.pt",
  en: "locales.en",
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

function itemLabel(
  t: Translate,
  { field, item, added }: Readonly<FieldPlace>,
): string {
  if (item === null) {
    return field;
  }
  return added
    ? t("fields.added", { index: item + 1 })
    : t("fields.item", { index: item + 1, field });
}

/** "EN corpo" / "PT item 2 · título" for a per-slide summary line. */
export function useViolationFieldLabel(): (
  violation: SlideValidationViolation,
) => string {
  const t = useTranslations("editorialWorkflow.review.fieldErrors");
  return useCallback(
    (violation: SlideValidationViolation): string => {
      const localeKey = LOCALE_LABEL_KEYS[violation.locale ?? ""];
      const locale = localeKey ? t(localeKey) : "";
      const place = fieldPlace(violation);
      const fieldKey = FIELD_LABEL_KEYS[place.field];
      const field = fieldKey ? t(fieldKey) : place.field;
      return [locale, itemLabel(t, { ...place, field })]
        .filter(Boolean)
        .join(" ");
    },
    [t],
  );
}
