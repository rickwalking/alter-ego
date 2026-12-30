"use client";

import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { AppearanceSwitch } from "@/components/appearance-switch";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { SkipLink } from "@/components/atoms/skip-link";
import { LanguageSwitcher } from "@/components/language-switcher";
import { NeonButton } from "@/components/atoms/neon-button";
import { MAIN_CONTENT_ID } from "@/constants/a11y";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { useInvitation, useInvitationToken } from "../hooks/use-guest";
import { problemOf } from "../lib/problem";
import { GuestSetup } from "./guest-setup";

const SKELETON_HEIGHT = 420;
const LINK_IS_WRONG = "invitation_not_valid";

/** Why the studio cannot be set up with this link. */
function NoInvitation({
  problem,
  retrying,
  onRetry,
}: Readonly<{
  problem: string;
  retrying: boolean;
  onRetry: () => void;
}>): React.ReactElement {
  const t = useTranslations("studioCompanies.guest");
  const isWrong = problem === LINK_IS_WRONG;
  return (
    <div className="max-w-prose">
      <h1 className="text-2xl font-bold text-text-primary">
        {t(isWrong ? "noLinkTitle" : "notLoaded")}
      </h1>
      <p role="alert" className="mt-3 text-text-muted">
        {t(`problems.${problem}`)}
      </p>
      {isWrong ? (
        <Link
          href={PUBLIC_ROUTE_PATHS.LOGIN}
          className="mt-6 inline-block text-neon-cyan underline underline-offset-4"
        >
          {t("alreadyIn")}
        </Link>
      ) : (
        <NeonButton className="mt-6" loading={retrying} onClick={onRetry}>
          {t("retry")}
        </NeonButton>
      )}
    </div>
  );
}

function GuestBody(): React.ReactElement {
  const token = useInvitationToken();
  const { data, error, isFetching, refetch } = useInvitation(token);
  if (token && data) {
    return <GuestSetup key={token} invitation={data} token={token} />;
  }
  if (token === "" || error) {
    return (
      <NoInvitation
        problem={error ? problemOf(error) : LINK_IS_WRONG}
        retrying={isFetching}
        onRetry={() => void refetch()}
      />
    );
  }
  return <NeonSkeleton height={SKELETON_HEIGHT} />;
}

/** The page of an invitation's link, open to whoever has it. */
export function GuestPage(): React.ReactElement {
  const tCommon = useTranslations("common");
  const locale = useLocale();
  return (
    <div className="min-h-screen bg-bg-deep text-text-primary">
      <SkipLink />
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[rgb(var(--rgb-fg)/0.1)] px-6 py-5">
        <span className="text-lg font-bold">{tCommon("appName")}</span>
        <div className="flex flex-wrap items-center gap-4">
          <LanguageSwitcher currentLocale={locale} variant="neon" />
          <AppearanceSwitch />
        </div>
      </header>
      <main
        id={MAIN_CONTENT_ID}
        tabIndex={-1}
        className="mx-auto max-w-5xl px-6 py-10"
      >
        <GuestBody />
      </main>
    </div>
  );
}
