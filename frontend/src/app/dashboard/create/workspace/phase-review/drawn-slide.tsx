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
