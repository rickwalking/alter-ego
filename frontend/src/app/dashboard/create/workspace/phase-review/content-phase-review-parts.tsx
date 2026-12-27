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
import type { DrawnSlide } from "@/modules/editorial";
import { ContentLocaleFields } from "./content-phase-locale-fields";
import { DrawnLabels, DrawnSentence, DrawnSource } from "./drawn-slide";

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

/**
 * One slide of the review.
 *
 * A slide that draws a sentence of the company shows that sentence and not its fields.
 */
export function ContentSlideRow({
  slide,
  drawn,
  policyVersion,
}: Readonly<{
  slide: LocalizedSlideReview;
  drawn: DrawnSlide | undefined;
  policyVersion: string | null | undefined;
}>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review");
  return (
    <div className="space-y-2 border-[var(--color-border)] border-b pb-3 last:border-0">
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-medium text-[var(--color-text)]">
          {t("slideLabel", { index: slide.slide_index })}
        </p>
        <SlideTypeBadge slideType={slide.slide_type} />
      </div>
      {drawn?.sentence_pt ? (
        <DrawnSentence drawn={drawn} />
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          <ContentLocaleFields
            slide={slide}
            policyVersion={policyVersion}
            localeKey="presentation_pt"
            localeLabel={t("localePt")}
          />
          <ContentLocaleFields
            slide={slide}
            policyVersion={policyVersion}
            localeKey="presentation_en"
            localeLabel={t("localeEn")}
          />
        </div>
      )}
      {drawn ? <DrawnLabels drawn={drawn} /> : null}
      {drawn?.source ? <DrawnSource source={drawn.source} /> : null}
    </div>
  );
}
