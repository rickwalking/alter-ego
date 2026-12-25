"use client";

import { useTranslations } from "next-intl";
import {
  COVER_SOURCES,
  type CoverSource,
  type CreateCarouselFormState,
} from "@/app/dashboard/create/types";
import {
  BG_CARD,
  NEON_AMBER,
  NEON_CYAN,
  NEON_CYAN_DIM,
  TEXT,
  TEXT_DIM,
} from "@/constants/neon";
import { SavedCoverChoice } from "@/modules/publishing";
import {
  INPUT_FOCUS_CLASS,
  sectionCardStyle,
  sectionHeaderStyle,
} from "./section-styles";

export interface CreateCoverSectionProps {
  form: CreateCarouselFormState;
  onChange: (patch: Partial<CreateCarouselFormState>) => void;
  /** The prompt field of a new cover. */
  promptField: React.ReactNode;
}

/** A new source starts with a new consent: it was given for another choice. */
function sourcePatch(
  coverSource: CoverSource,
): Partial<CreateCarouselFormState> {
  return { coverSource, coverConsent: false };
}

/** "New cover": the description, what is sent where, and the owner's yes. */
function NewCoverFields({
  form,
  onChange,
  promptField,
}: Readonly<CreateCoverSectionProps>): React.ReactElement {
  const t = useTranslations("create.cover");
  return (
    <div className="flex flex-col gap-3">
      <p className="text-xs" style={{ color: TEXT_DIM }}>
        {t("newHint")}
      </p>
      {promptField}
      <label className="flex items-start gap-2 text-xs">
        <input
          type="checkbox"
          className={`mt-0.5 ${INPUT_FOCUS_CLASS}`}
          checked={form.coverConsent}
          onChange={(e) => onChange({ coverConsent: e.target.checked })}
        />
        <span>{t("consent")}</span>
      </label>
    </div>
  );
}

/** "Saved cover": the library, and a reminder while none is chosen. */
function SavedCoverFields({
  form,
  onChange,
}: Readonly<
  Pick<CreateCoverSectionProps, "form" | "onChange">
>): React.ReactElement {
  const t = useTranslations("create.cover");
  return (
    <div>
      <SavedCoverChoice
        selectedId={form.savedCoverId}
        onSelect={(savedCoverId) => onChange({ savedCoverId })}
      />
      {!form.savedCoverId && (
        <p role="note" className="mt-3 text-xs" style={{ color: NEON_AMBER }}>
          {t("savedRequired")}
        </p>
      )}
    </div>
  );
}

/**
 * "Capa do slide 1": the library photo, a cover saved from another carousel,
 * or a new one made after the carousel is created.
 */
export function CreateCoverSection({
  form,
  onChange,
  promptField,
}: Readonly<CreateCoverSectionProps>): React.ReactElement {
  const t = useTranslations("create.cover");
  return (
    <div style={sectionCardStyle}>
      <div style={sectionHeaderStyle}>{t("title")}</div>
      <div
        role="radiogroup"
        aria-label={t("title")}
        className="mb-3.5 grid grid-cols-1 gap-2.5 sm:grid-cols-3"
      >
        {Object.values(COVER_SOURCES).map((source) => {
          const selected = form.coverSource === source;
          return (
            <button
              key={source}
              type="button"
              role="radio"
              aria-checked={selected}
              onClick={() => onChange(sourcePatch(source))}
              className={`cursor-pointer rounded-lg p-3.5 text-left ${INPUT_FOCUS_CLASS}`}
              style={{
                background: selected ? NEON_CYAN_DIM : BG_CARD,
                border: `1px solid ${selected ? NEON_CYAN : "rgb(var(--rgb-fg) / 0.06)"}`,
              }}
            >
              <span
                className="text-[13px] font-semibold"
                style={{ color: TEXT }}
              >
                {t(`${source}.name`)}
              </span>
              <span
                className="mt-1 block text-[11px]"
                style={{ color: TEXT_DIM }}
              >
                {t(`${source}.desc`)}
              </span>
            </button>
          );
        })}
      </div>
      {form.coverSource === COVER_SOURCES.SAVED && (
        <SavedCoverFields form={form} onChange={onChange} />
      )}
      {form.coverSource === COVER_SOURCES.NEW && (
        <NewCoverFields
          form={form}
          onChange={onChange}
          promptField={promptField}
        />
      )}
    </div>
  );
}
