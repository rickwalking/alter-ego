"use client";

import { useTranslations } from "next-intl";
import { usePersonalDeployment } from "@/components/providers";
import { NeonBadge } from "@/components/atoms/neon-badge";
import {
  NeonAlert,
  NeonAlertDescription,
} from "@/components/molecules/neon-alert";
import type {
  EditorialWorkflowState,
  LocalizedSlideReview,
} from "@/modules/publishing";
import {
  slideDomId,
  SlideViolationSummary,
  violationsForSlide,
  type DrawnSlide,
  type SlideFieldErrorState,
} from "@/modules/editorial";
import {
  CONTENT_REVIEW_ID_PREFIX,
  ContentLocaleFields,
} from "./content-phase-locale-fields";
import { DrawnLabels, DrawnSentence, DrawnSource } from "./drawn-slide";
import type { contentEditHandlers } from "./content-edit-handlers";

/** Title, policy badge, the image-prompt count and the blocking alerts. */
export function ContentReviewHeader({
  policyVersion,
  imagePrompts,
  contentGateBlocked,
  approvalBlocked,
}: Readonly<{
  policyVersion: string | null | undefined;
  imagePrompts: EditorialWorkflowState["slide_image_prompts"];
  contentGateBlocked: boolean;
  approvalBlocked: boolean;
}>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review");
  const personal = usePersonalDeployment();
  const promptCount = imagePrompts?.length ?? 0;
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium">{t("contentTitle")}</p>
        {personal && policyVersion ? (
          <NeonBadge variant="outline">
            {t("presentationPolicy", { version: policyVersion })}
          </NeonBadge>
        ) : null}
      </div>

      {promptCount > 0 ? (
        <p className="text-[var(--color-text-muted)] text-xs">
          {t("imagePromptsLink", { count: promptCount })}
        </p>
      ) : null}

      {contentGateBlocked ? (
        <NeonAlert variant="destructive">
          <NeonAlertDescription>{t("contentGateBlocked")}</NeonAlertDescription>
        </NeonAlert>
      ) : null}

      {approvalBlocked ? (
        <NeonAlert variant="destructive">
          <NeonAlertDescription>
            {t("presentationBlocked")}
          </NeonAlertDescription>
        </NeonAlert>
      ) : null}
    </>
  );
}

const NAMED_SLIDE_TYPES: ReadonlySet<string> = new Set([
  "intro",
  "summary",
  "content",
  "closing",
  "cta",
]);

/** What the slide is for: in words for a company, the stored type on the personal studio. */
function SlideTypeBadge({
  slideType,
}: Readonly<{ slideType: string }>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review.slideTypes");
  const named = !usePersonalDeployment() && NAMED_SLIDE_TYPES.has(slideType);
  return (
    <NeonBadge variant="secondary">
      {named ? t(slideType) : slideType}
    </NeonBadge>
  );
}

type ContentHandlers = ReturnType<typeof contentEditHandlers> | null;

/** The PT and EN fields side by side (editable when handlers exist). */
function SlideFields({
  slide,
  policyVersion,
  errors,
  handlers,
}: Readonly<{
  slide: LocalizedSlideReview;
  policyVersion: string | null | undefined;
  errors: SlideFieldErrorState;
  handlers: ContentHandlers;
}>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review");
  const localeProps = {
    slide,
    policyVersion,
    fieldErrors: errors.fieldErrors,
    onCopyChange: handlers?.onCopyChange,
    onStructuredItemChange: handlers?.onStructuredItemChange,
    onExtraChange: handlers?.onExtraChange,
    onStructuredListChange: handlers?.onStructuredListChange,
  };
  return (
    <div className="grid gap-3 md:grid-cols-2">
      <ContentLocaleFields
        {...localeProps}
        localeKey="presentation_pt"
        localeLabel={t("localePt")}
      />
      <ContentLocaleFields
        {...localeProps}
        localeKey="presentation_en"
        localeLabel={t("localeEn")}
      />
    </div>
  );
}

/**
 * One slide of the review.
 *
 * A slide that draws a sentence of the company shows that sentence. Its own fields
 * stay only where they can be edited, because the checks still read them.
 */
export function ContentSlideRow({
  slide,
  drawn,
  policyVersion,
  errors,
  handlers,
}: Readonly<{
  slide: LocalizedSlideReview;
  drawn: DrawnSlide | undefined;
  policyVersion: string | null | undefined;
  errors: SlideFieldErrorState;
  handlers: ContentHandlers;
}>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review");
  const sentence = drawn?.sentence_pt ? drawn : undefined;
  return (
    <div
      id={slideDomId(CONTENT_REVIEW_ID_PREFIX, slide.slide_index)}
      tabIndex={-1}
      className="space-y-2 border-[var(--color-border)] border-b pb-3 last:border-0"
    >
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-medium text-[var(--color-text)]">
          {t("slideLabel", { index: slide.slide_index })}
        </p>
        <SlideTypeBadge slideType={slide.slide_type} />
      </div>
      {sentence ? (
        <DrawnSentence drawn={sentence} editable={handlers !== null} />
      ) : null}
      {handlers || !sentence ? (
        <SlideFields
          slide={slide}
          policyVersion={policyVersion}
          errors={errors}
          handlers={handlers}
        />
      ) : null}
      {drawn ? <DrawnLabels drawn={drawn} /> : null}
      {drawn?.source ? <DrawnSource source={drawn.source} /> : null}
      {handlers ? (
        <SlideViolationSummary
          slideIndex={slide.slide_index}
          violations={violationsForSlide(errors.open, slide.slide_index)}
        />
      ) : null}
    </div>
  );
}
