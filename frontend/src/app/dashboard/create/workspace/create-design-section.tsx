"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { PHOTO_EDITORIAL_PRESET } from "@/constants/create";
import {
  BG_CARD,
  NEON_CYAN,
  NEON_CYAN_DIM,
  TEXT,
  TEXT_MUTED,
} from "@/constants/neon";
import {
  SLIDE_DESIGNS,
  SLIDE_DESIGN_PREVIEW,
  STUDIO_DESIGN,
  type SlideDesign,
  type SlideDesignOption,
} from "@/constants/slide-designs";
import {
  usualImagePreset,
  type CreateCarouselFormState,
} from "@/app/dashboard/create/types";
import { cn } from "@/lib/utils";
import { SectionNumber } from "./section-number";
import {
  INPUT_FOCUS_CLASS,
  sectionCardStyle,
  sectionHeaderStyle,
} from "./section-styles";

const DESIGN_HEADING_ID = "create-design-heading";
const DESIGN_SECTION_NUMBER = 2;
/** On a phone only the chosen design is shown large, so that all of them fit. */
const SMALL_PREVIEW_CLASS = "w-24 shrink-0 sm:mb-2 sm:w-full";

export interface CreateDesignSectionProps {
  form: CreateCarouselFormState;
  onChange: (patch: Partial<CreateCarouselFormState>) => void;
}

/**
 * The preset that goes with a design. A family is made for photographs; going
 * back to the studio design undoes that, unless the owner picked another
 * preset in between.
 */
function presetFor(form: CreateCarouselFormState, design: SlideDesign): string {
  const pickedByHand = form.imagePreset !== PHOTO_EDITORIAL_PRESET;
  if (design === STUDIO_DESIGN && pickedByHand) {
    return form.imagePreset;
  }
  return usualImagePreset(form.contentMode, design);
}

interface DesignCardProps {
  option: SlideDesignOption;
  selected: boolean;
  onSelect: () => void;
}

function cardStyle(selected: boolean): React.CSSProperties {
  return {
    background: selected ? NEON_CYAN_DIM : BG_CARD,
    border: `1px solid ${selected ? NEON_CYAN : "rgb(var(--rgb-fg) / 0.06)"}`,
    borderRadius: "8px",
    padding: "10px",
    cursor: "pointer",
    textAlign: "left",
    color: "inherit",
    fontFamily: "inherit",
  };
}

function DesignCard({
  option,
  selected,
  onSelect,
}: Readonly<DesignCardProps>): React.ReactElement {
  const t = useTranslations("create.design.options");
  return (
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      onClick={onSelect}
      className={cn(
        INPUT_FOCUS_CLASS,
        "relative",
        !selected && "max-sm:flex max-sm:items-center max-sm:gap-3",
      )}
      style={cardStyle(selected)}
    >
      <Image
        src={option.preview}
        alt=""
        width={SLIDE_DESIGN_PREVIEW.WIDTH}
        height={SLIDE_DESIGN_PREVIEW.HEIGHT}
        className={cn(
          "h-auto rounded",
          selected ? "mb-2 w-full" : SMALL_PREVIEW_CLASS,
        )}
        unoptimized
      />
      <span className="block text-xs font-semibold" style={{ color: TEXT }}>
        {t(`${option.labelKey}.name`)}
      </span>
      <span
        className={cn("mt-1 block text-xs", !selected && "max-sm:sr-only")}
        style={{ color: TEXT_MUTED }}
      >
        {t(`${option.labelKey}.desc`)}
      </span>
    </button>
  );
}

/** The design of the slides, chosen from a picture of three of them. */
export function CreateDesignSection({
  form,
  onChange,
}: Readonly<CreateDesignSectionProps>): React.ReactElement {
  const t = useTranslations("create.design");
  const choose = (design: SlideDesign): void => {
    if (design !== form.visualTemplate) {
      onChange({
        visualTemplate: design,
        imagePreset: presetFor(form, design),
      });
    }
  };
  return (
    <div style={sectionCardStyle}>
      <div style={sectionHeaderStyle} id={DESIGN_HEADING_ID}>
        <SectionNumber num={DESIGN_SECTION_NUMBER} />
        {t("title")}
      </div>
      <div
        role="radiogroup"
        aria-labelledby={DESIGN_HEADING_ID}
        className="grid grid-cols-1 gap-2.5 sm:grid-cols-2"
      >
        {SLIDE_DESIGNS.map((option) => (
          <DesignCard
            key={option.labelKey}
            option={option}
            selected={option.value === form.visualTemplate}
            onSelect={() => choose(option.value)}
          />
        ))}
      </div>
      {form.visualTemplate !== STUDIO_DESIGN && (
        <p role="note" className="mt-3 text-xs" style={{ color: TEXT_MUTED }}>
          {t("ownColours")}
        </p>
      )}
    </div>
  );
}
