"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";
import {
  IG_MAX_CHARS,
  IG_MAX_HASHTAGS,
  LINKEDIN_MAX_CHARS,
} from "@/modules/publishing/distribution/lib/copy-limits";
import { TextPanel } from "./text-panel";
import type { ReviewTextsProps, ReviewTextTab } from "./types";

const CAPTION_LIMITS = { characters: IG_MAX_CHARS, hashtags: IG_MAX_HASHTAGS };
const LINKEDIN_LIMITS = { characters: LINKEDIN_MAX_CHARS };

/** The caption, in Portuguese only. */
function CaptionPanel({
  editor,
  history,
  language,
}: Readonly<ReviewTextsProps>): React.ReactElement {
  const t = useTranslations("reviewPage.texts");
  return (
    <TextPanel
      editor={editor}
      field="caption"
      history={history}
      limits={CAPTION_LIMITS}
      names={{
        edit: t("caption.edit"),
        label: t("caption.label"),
        placeholder: t("caption.placeholder"),
        empty: t("caption.empty"),
      }}
      note={language === "en" ? t("caption.portugueseOnly") : undefined}
    />
  );
}

/** The LinkedIn post of the language the slides show. */
function LinkedInPanel({
  editor,
  history,
  language,
}: Readonly<ReviewTextsProps>): React.ReactElement {
  const t = useTranslations("reviewPage.texts");
  return (
    <TextPanel
      key={language}
      editor={editor}
      field={language === "pt" ? "linkedinPt" : "linkedinEn"}
      history={history}
      limits={LINKEDIN_LIMITS}
      names={{
        edit: t("linkedin.edit"),
        label: t("linkedin.label", { language: language.toUpperCase() }),
        placeholder: t("linkedin.placeholder"),
        empty: t("linkedin.empty"),
      }}
    />
  );
}

/** The texts that go with the slides, one at a time. */
export function ReviewTexts(
  props: Readonly<ReviewTextsProps>,
): React.ReactElement {
  const { hasLinkedIn, blog } = props;
  const t = useTranslations("reviewPage.texts");
  const [active, setActive] = useState<ReviewTextTab>("caption");
  const tabs: readonly ReviewTextTab[] = [
    "caption",
    ...(hasLinkedIn ? (["linkedin"] as const) : []),
    ...(blog ? (["blog"] as const) : []),
  ];
  return (
    <section aria-label={t("title")}>
      <div
        role="tablist"
        aria-label={t("title")}
        className="mb-4 flex gap-6 border-b border-[var(--color-border)]"
      >
        {tabs.map((tab) => (
          <button
            key={tab}
            type="button"
            role="tab"
            aria-selected={tab === active}
            onClick={() => setActive(tab)}
            className={cn(
              "-mb-px border-b-2 py-2.5 [@media(pointer:coarse)]:min-h-11",
              tab === active
                ? "border-neon-cyan text-text-primary"
                : "border-transparent text-text-muted hover:text-text-primary",
            )}
          >
            {t(`tabs.${tab}`)}
          </button>
        ))}
      </div>
      <div role="tabpanel" aria-label={t(`tabs.${active}`)}>
        {active === "caption" ? <CaptionPanel {...props} /> : null}
        {active === "linkedin" ? <LinkedInPanel {...props} /> : null}
        {active === "blog" ? blog : null}
      </div>
    </section>
  );
}
