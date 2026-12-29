"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { MeetTheTeamLink } from "@/app/dashboard/meet-the-team/meet-the-team-link";
import { useDeployment } from "@/components/providers";
import { useBusinessProfile } from "@/modules/business-profile";
import { CompanyCreateForm } from "./company-create-form";
import { COMPANY_CREATE_GRID_CLASS } from "./company-create-grid";
import { CompanyCreateSkeleton } from "./company-create-skeleton";
import { CompanyPreview } from "./company-preview";

/** Why creation is off, a retry, and the create button still disabled. */
function ProfileUnavailable({
  retrying,
  onRetry,
}: Readonly<{ retrying: boolean; onRetry: () => void }>): React.ReactElement {
  const t = useTranslations("companyCreate");
  return (
    <div className="flex max-w-prose flex-col items-start gap-4">
      <div role="alert">
        <h2 className="text-lg font-bold">{t("error.title")}</h2>
        <p className="mt-2 text-text-muted">{t("error.body")}</p>
      </div>
      <div className="flex flex-wrap gap-3">
        <NeonButton onClick={onRetry} loading={retrying}>
          {t("error.retry")}
        </NeonButton>
        <NeonButton variant="outline" disabled>
          {t("submit")}
        </NeonButton>
      </div>
    </div>
  );
}

function CompanyCreateBody(): React.ReactElement {
  const { data: profile, isError, isFetching, refetch } = useBusinessProfile();
  if (profile) {
    return (
      <div className={COMPANY_CREATE_GRID_CLASS}>
        <CompanyCreateForm profile={profile} />
        <CompanyPreview profileKey={profile.key} />
      </div>
    );
  }
  if (isError) {
    return (
      <ProfileUnavailable
        retrying={isFetching}
        onRetry={() => void refetch()}
      />
    );
  }
  return <CompanyCreateSkeleton />;
}

/**
 * The create screen of a company: its formats and nothing else. A company the personal
 * installation serves has no main page, so the way to the agents starts here.
 */
export function CompanyCreate(): React.ReactElement {
  const t = useTranslations("companyCreate");
  const hasMainPage = useDeployment().company === null;
  return (
    <div className="flex-1 text-text-primary">
      <NeonTopBar title={t("title")} />
      <div className="mx-auto max-w-[1160px] px-4 py-8 md:px-8 md:py-10">
        {hasMainPage ? null : (
          <div className="mb-6">
            <MeetTheTeamLink />
          </div>
        )}
        <CompanyCreateBody />
      </div>
    </div>
  );
}
