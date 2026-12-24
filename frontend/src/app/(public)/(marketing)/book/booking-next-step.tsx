import Link from "next/link";
import type { ReactNode } from "react";
import { SOCIAL_LINKS } from "@/constants/social";
import type { BookingNextStepProps } from "./types";

function LinkedInLink({
  label,
  className,
}: Readonly<{ label: string; className: string }>): React.ReactElement {
  return (
    <a
      href={SOCIAL_LINKS.LINKEDIN}
      target="_blank"
      rel="noopener noreferrer"
      className={className}
    >
      {label}
    </a>
  );
}

/** Where to go next: the scheduler when it is configured, LinkedIn always. */
export function BookingNextStep({
  t,
  serviceName,
  schedulerHref,
  privacyPath,
}: Readonly<BookingNextStepProps>): React.ReactElement {
  const privacy = (chunks: ReactNode): ReactNode => (
    <Link
      href={privacyPath}
      className="text-neon-cyan underline underline-offset-4"
    >
      {chunks}
    </Link>
  );
  return (
    <section className="mt-12 space-y-4 text-text-muted">
      <h2 className="text-2xl font-bold text-text-primary">{t("nextTitle")}</h2>
      <p role="status" className="text-text-primary">
        {t("about", { service: serviceName })}
      </p>
      <p>{t(schedulerHref ? "schedulerBody" : "unavailable")}</p>
      <div className="landing-cta-row pt-2">
        <div className="landing-cta-pair" data-testid="booking-actions">
          {schedulerHref ? (
            <a
              href={schedulerHref}
              rel="noreferrer"
              className="landing-cta-primary"
            >
              {t("schedulerCta")}
            </a>
          ) : null}
          <LinkedInLink
            label={t("linkedInCta")}
            className={
              schedulerHref ? "landing-cta-ghost" : "landing-cta-primary"
            }
          />
        </div>
      </div>
      <p className="pt-2 text-sm">{t.rich("privacy", { link: privacy })}</p>
    </section>
  );
}
