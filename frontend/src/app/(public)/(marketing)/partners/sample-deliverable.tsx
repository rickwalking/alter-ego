import type { ReactNode } from "react";
import { NEON_CARD_BORDER } from "@/constants/neon";
import type { PartnersSectionProps } from "./types";

const SAMPLE_TITLE_ID = "partner-sample-title";
const FOUND = ["timeLimit", "emptyAnswer", "secondModel"] as const;

function SamplePart({
  title,
  children,
}: Readonly<{ title: string; children: ReactNode }>): React.ReactElement {
  return (
    <div className="mt-6">
      <h3 className="font-bold text-text-primary">{title}</h3>
      <div className="mt-2 text-text-muted">{children}</div>
    </div>
  );
}

/** A short assessment of this site's own writing tool, labelled as such. */
export function SampleDeliverable({
  t,
}: Readonly<PartnersSectionProps>): React.ReactElement {
  return (
    <section aria-labelledby={SAMPLE_TITLE_ID} className="mt-16">
      <h2 id={SAMPLE_TITLE_ID} className="text-2xl font-bold text-text-primary">
        {t("sample.title")}
      </h2>
      <p className="mt-2 text-text-muted">{t("sample.intro")}</p>
      <div
        className="mt-6 rounded-lg border bg-bg-card p-5 sm:p-8"
        style={{ borderColor: NEON_CARD_BORDER }}
      >
        <p className="text-sm font-semibold text-neon-cyan">
          {t("sample.label")}
        </p>
        <SamplePart title={t("sample.question.name")}>
          <p>{t("sample.question.text")}</p>
        </SamplePart>
        <SamplePart title={t("sample.found.name")}>
          <ul className="list-disc space-y-2 pl-6">
            {FOUND.map((item) => (
              <li key={item}>{t(`sample.found.items.${item}`)}</li>
            ))}
          </ul>
        </SamplePart>
        <SamplePart title={t("sample.missing.name")}>
          <p>{t("sample.missing.text")}</p>
        </SamplePart>
        <SamplePart title={t("sample.next.name")}>
          <p>{t("sample.next.text")}</p>
        </SamplePart>
        <SamplePart title={t("sample.limits.name")}>
          <p>{t("sample.limits.text")}</p>
        </SamplePart>
      </div>
    </section>
  );
}
