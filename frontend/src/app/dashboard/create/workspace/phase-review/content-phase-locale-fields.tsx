"use client";

import { useTranslations } from "next-intl";
import {
  EmphasizedText,
  isPresentationStructuredItemList,
  listPresentationStructuredItems,
  listStructuredExtras,
  presentationBody,
  presentationHeading,
  PRESENTATION_STRUCTURED_ITEM_LIST_KEYS,
  PresentationStructuredItems,
  resolveBodyBudget,
  resolveHeadingBudget,
  type PresentationLocaleKey,
} from "@/modules/editorial";
import type { LocalizedSlideReview } from "@/modules/publishing";

import { CopyLengthCounter } from "./copy-length-counter";
import { IconRow, ReadOnlyExtra } from "./content-phase-readonly-extras";

export interface ContentLocaleFieldsProps {
  slide: LocalizedSlideReview;
  localeKey: PresentationLocaleKey;
  localeLabel: string;
  /** Drives the copy budgets (every policy version has them). */
  policyVersion?: string | null;
}

function hasItems(presentation: Record<string, unknown>): boolean {
  return PRESENTATION_STRUCTURED_ITEM_LIST_KEYS.some((key) =>
    isPresentationStructuredItemList(presentation[key]),
  );
}

/** What a slide has besides its title and text. */
function PresentationExtras({
  slide,
  localeKey,
  localeLabel,
}: Readonly<ContentLocaleFieldsProps>): React.ReactElement {
  const presentation = slide[localeKey];
  const extras = listStructuredExtras(presentation);
  return (
    <>
      <IconRow presentation={presentation} localeLabel={localeLabel} />
      {hasItems(presentation) ? (
        <PresentationStructuredItems
          items={listPresentationStructuredItems(presentation)}
        />
      ) : null}
      {extras.length > 0 ? (
        <div className="space-y-1 pt-1">
          {extras.map(({ key, value }) => (
            <ReadOnlyExtra
              key={`${localeLabel}-${key}`}
              extraKey={key}
              value={value}
            />
          ))}
        </div>
      ) : null}
    </>
  );
}

/** One language of a slide, to read. */
export function ContentLocaleFields(
  props: Readonly<ContentLocaleFieldsProps>,
): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review");
  const { slide, localeKey, localeLabel, policyVersion } = props;
  const presentation = slide[localeKey];
  const heading = presentationHeading(presentation, t("untitledSlide"));
  const body = presentationBody(presentation);
  const headingBudget = resolveHeadingBudget(slide.slide_type, policyVersion);
  const bodyBudget = resolveBodyBudget(slide.slide_type, policyVersion);
  return (
    <div className="space-y-1 rounded-md border border-[var(--color-border)] p-2">
      <p className="font-medium text-[var(--color-text-muted)] text-xs uppercase tracking-wide">
        {localeLabel}
      </p>
      <p className="font-medium text-[var(--color-text)]">
        <EmphasizedText text={heading} />
      </p>
      {headingBudget ? (
        <CopyLengthCounter value={heading} budget={headingBudget} />
      ) : null}
      <p className="whitespace-pre-wrap text-[var(--color-text-muted)] text-xs">
        <EmphasizedText text={body} />
      </p>
      {bodyBudget ? (
        <CopyLengthCounter value={body} budget={bodyBudget} />
      ) : null}
      <PresentationExtras {...props} />
    </div>
  );
}
