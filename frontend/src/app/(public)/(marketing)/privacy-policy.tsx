import type { ReactNode } from "react";
import { getTranslations } from "next-intl/server";
import { MarketingFooter } from "@/app/(public)/(marketing)/marketing-footer";
import { NEON_CYAN, TEXT, TEXT_MUTED } from "@/constants/neon";
import { SCHEDULER_PRIVACY_URL, SOCIAL_LINKS } from "@/constants/social";
import type { SupportedLocale } from "@/i18n/config";
import { toDateLocaleTag } from "@/lib/locale-format";
import type { PrivacyPolicyProps, Translator } from "./types";

const PRIVACY_NAMESPACE = "privacy";
const HOME_NAMESPACE = "home";
const PRIVACY_MAX_WIDTH_PX = 760;

/** The language tag of each policy text. */
const POLICY_LANG: Record<SupportedLocale, string> = {
  en: "en",
  pt: toDateLocaleTag("pt"),
};

const strong = (chunks: ReactNode): ReactNode => <strong>{chunks}</strong>;

function externalLink(href: string): (chunks: ReactNode) => ReactNode {
  return function ExternalLink(chunks) {
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        style={{ color: NEON_CYAN }}
        className="underline underline-offset-4"
      >
        {chunks}
      </a>
    );
  };
}

function PolicySection({
  heading,
  children,
}: Readonly<{ heading: string; children: ReactNode }>): React.ReactElement {
  return (
    <section className="mt-10 space-y-4">
      <h2 className="text-2xl font-bold" style={{ color: TEXT }}>
        {heading}
      </h2>
      {children}
    </section>
  );
}

function DataSection({ t }: Readonly<{ t: Translator }>): React.ReactElement {
  return (
    <PolicySection heading={t("data.heading")}>
      <ul className="list-disc space-y-2 pl-6">
        <li>{t.rich("data.visits", { strong })}</li>
        <li>{t.rich("data.cookies", { strong })}</li>
        <li>{t.rich("data.chat", { strong })}</li>
        <li>{t.rich("data.meta", { strong })}</li>
      </ul>
      <p>{t("data.closing")}</p>
    </PolicySection>
  );
}

function BookingSection({
  t,
}: Readonly<{ t: Translator }>): React.ReactElement {
  return (
    <PolicySection heading={t("booking.heading")}>
      <p>{t("booking.scheduler")}</p>
      <p>{t("booking.data")}</p>
      <p>{t("booking.use")}</p>
      <p>
        {t.rich("booking.policy", {
          link: externalLink(SCHEDULER_PRIVACY_URL),
        })}
      </p>
    </PolicySection>
  );
}

function PolicyBody({ t }: Readonly<{ t: Translator }>): React.ReactElement {
  return (
    <>
      <PolicySection heading={t("about.heading")}>
        <p>{t("about.intro")}</p>
        <p>{t.rich("about.metaApp", { strong })}</p>
      </PolicySection>
      <DataSection t={t} />
      <BookingSection t={t} />
      <PolicySection heading={t("retention.heading")}>
        <p>{t("retention.body")}</p>
      </PolicySection>
      <PolicySection heading={t("rights.heading")}>
        <p>
          {t.rich("rights.body", { link: externalLink(SOCIAL_LINKS.LINKEDIN) })}
        </p>
      </PolicySection>
    </>
  );
}

/** The policy and footer texts in the language of the policy. */
export async function loadPolicy(
  locale: SupportedLocale,
): Promise<PrivacyPolicyProps> {
  const [t, home] = await Promise.all([
    getTranslations({ locale, namespace: PRIVACY_NAMESPACE }),
    getTranslations({ locale, namespace: HOME_NAMESPACE }),
  ]);
  return { t, home, locale };
}

/**
 * The privacy policy and the marketing footer in one language, whatever the
 * visitor's own: each address always shows the same text.
 */
export function PrivacyPolicy({
  t,
  home,
  locale,
}: Readonly<PrivacyPolicyProps>): React.ReactElement {
  return (
    <>
      <article
        lang={POLICY_LANG[locale]}
        className="mx-auto break-words px-6 py-16 text-base leading-relaxed"
        style={{ maxWidth: `${PRIVACY_MAX_WIDTH_PX}px`, color: TEXT_MUTED }}
      >
        <h1
          className="text-4xl font-extrabold tracking-tight sm:text-5xl"
          style={{ color: TEXT }}
        >
          {t("title")}
        </h1>
        <p className="mt-4 text-sm">{t("updated")}</p>
        <PolicyBody t={t} />
      </article>
      <div lang={POLICY_LANG[locale]}>
        <MarketingFooter t={home} locale={locale} />
      </div>
    </>
  );
}
