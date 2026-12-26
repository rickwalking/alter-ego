"use client";

import { useTranslations } from "next-intl";
import type { DrawnSlide } from "@/modules/editorial";

/** The sentence the last slide draws, in both languages, in place of its copy. */
export function DrawnSentence({
  drawn,
  editable,
}: Readonly<{ drawn: DrawnSlide; editable: boolean }>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review");
  const sentences = [
    { label: t("localePt"), lang: "pt-BR", text: drawn.sentence_pt },
    { label: t("localeEn"), lang: "en", text: drawn.sentence_en },
  ];
  return (
    <div className="space-y-2">
      <dl className="grid gap-3 md:grid-cols-2">
        {sentences.map((each) => (
          <div
            key={each.lang}
            className="space-y-1 rounded-md border border-[var(--color-border)] p-2"
          >
            <dt className="font-medium text-[var(--color-text-muted)] text-xs uppercase tracking-wide">
              {each.label}
            </dt>
            <dd lang={each.lang} className="text-[var(--color-text)]">
              {each.text}
            </dd>
          </div>
        ))}
      </dl>
      <p className="text-[var(--color-text-muted)] text-xs">
        {t(editable ? "drawn.fieldsNotShown" : "drawn.sentence")}
      </p>
    </div>
  );
}

/** The source in the footer of the slide. */
export function DrawnSource({
  source,
}: Readonly<{ source: string }>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review");
  return (
    <p className="text-[var(--color-text-muted)] text-xs">
      {t("drawn.source", { source })}
    </p>
  );
}

/** The words written by hand inside the drawing, in both languages. */
export function DrawnLabels({
  drawn,
}: Readonly<{ drawn: DrawnSlide }>): React.ReactElement | null {
  const t = useTranslations("editorialWorkflow.review");
  const labels = [
    { label: t("localePt"), lang: "pt-BR", texts: drawn.labels_pt ?? [] },
    { label: t("localeEn"), lang: "en", texts: drawn.labels_en ?? [] },
  ].filter((each) => each.texts.length > 0);
  if (labels.length === 0) {
    return null;
  }
  return (
    <dl className="space-y-0.5 text-[var(--color-text-muted)] text-xs">
      {labels.map((each) => (
        <div key={each.lang} className="flex flex-wrap gap-x-1">
          <dt>{t("drawn.labels", { language: each.label })}</dt>
          <dd lang={each.lang} className="text-[var(--color-text)]">
            {each.texts.join(" · ")}
          </dd>
        </div>
      ))}
    </dl>
  );
}
