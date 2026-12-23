import Link from "next/link";
import { getTranslations } from "next-intl/server";
import { MarketingFooter } from "@/app/(public)/(marketing)/marketing-footer";
import { NEON_CARD_BORDER } from "@/constants/neon";
import { bookingPath } from "@/constants/service-catalog";
import { getRequestLocale } from "@/i18n/request-locale";
import { SampleDeliverable } from "./sample-deliverable";
import type { PartnersSectionProps, PartnersViewProps } from "./types";

const STEPS_TITLE_ID = "partner-steps-title";
const STEPS = [
  "call",
  "nda",
  "assessment",
  "scope",
  "build",
  "handover",
] as const;
const TERMS = [
  "whiteLabel",
  "meetings",
  "nda",
  "ownership",
  "hours",
  "firstStep",
  "rates",
] as const;

/** What the partner page shows. */
export async function loadPartners(): Promise<PartnersViewProps> {
  const [locale, t, home] = await Promise.all([
    getRequestLocale(),
    getTranslations("partners"),
    getTranslations("home"),
  ]);
  return { t, locale, privacyLabel: home("footer.privacy") };
}

function BookCall({ t }: Readonly<PartnersSectionProps>): React.ReactElement {
  return (
    <div className="mt-8">
      <Link href={bookingPath("partner")} className="landing-cta-primary">
        {t("cta")}
      </Link>
      <p className="mt-4 text-sm text-text-muted">{t("ctaNote")}</p>
    </div>
  );
}

function Steps({ t }: Readonly<PartnersSectionProps>): React.ReactElement {
  return (
    <section className="mt-16">
      <h2 id={STEPS_TITLE_ID} className="text-2xl font-bold text-text-primary">
        {t("steps.title")}
      </h2>
      <ol
        aria-labelledby={STEPS_TITLE_ID}
        className="mt-6 list-none space-y-6 p-0"
      >
        {STEPS.map((step, index) => (
          <li key={step} className="flex gap-4">
            <span
              aria-hidden="true"
              className="flex size-8 shrink-0 items-center justify-center rounded bg-neon-cyan-dim font-semibold text-neon-cyan"
            >
              {index + 1}
            </span>
            <div className="min-w-0">
              <h3 className="text-lg font-bold text-text-primary">
                {t(`steps.items.${step}.name`)}
              </h3>
              <p className="mt-1 text-text-muted">
                {t(`steps.items.${step}.text`)}
              </p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Terms({ t }: Readonly<PartnersSectionProps>): React.ReactElement {
  return (
    <section className="mt-16">
      <h2 className="text-2xl font-bold text-text-primary">
        {t("terms.title")}
      </h2>
      <dl className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2">
        {TERMS.map((term) => (
          <div
            key={term}
            className="min-w-0 rounded-lg border bg-bg-card p-5 last:md:col-span-2"
            style={{ borderColor: NEON_CARD_BORDER }}
          >
            <dt className="text-lg font-bold text-text-primary">
              {t(`terms.items.${term}.name`)}
            </dt>
            <dd className="mt-2 text-sm leading-relaxed text-text-muted">
              {t(`terms.items.${term}.text`)}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

/** The partner page: the steps, the terms, a sample and the way to book. */
export function PartnersView({
  t,
  locale,
  privacyLabel,
}: Readonly<PartnersViewProps>): React.ReactElement {
  return (
    <>
      <div className="mx-auto max-w-[900px] break-words px-6 py-16 text-base leading-relaxed">
        <h1 className="text-4xl font-extrabold tracking-tight text-text-primary sm:text-5xl">
          {t("title")}
        </h1>
        <p className="mt-4 max-w-[65ch] text-lg text-text-muted">
          {t("intro")}
        </p>
        <BookCall t={t} />
        <Steps t={t} />
        <Terms t={t} />
        <SampleDeliverable t={t} />
        <BookCall t={t} />
      </div>
      <MarketingFooter privacyLabel={privacyLabel} locale={locale} />
    </>
  );
}
