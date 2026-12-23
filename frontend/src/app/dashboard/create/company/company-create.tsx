"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { useBusinessProfile } from "@/modules/business-profile";
import { CompanyCreateForm } from "./company-create-form";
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
  const t = useTranslations("companyCreate");
  const { data: profile, isError, isFetching, refetch } = useBusinessProfile();
  if (profile) {
    return (
      <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,400px)] xl:gap-16">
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
  return (
    <p role="status" className="flex items-center gap-3 text-text-muted">
      <NeonSpinner size="sm" />
      {t("loading")}
    </p>
  );
}

/** The create screen of a company deployment: its formats and nothing else. */
export function CompanyCreate(): React.ReactElement {
  const t = useTranslations("companyCreate");
  return (
    <div className="flex-1 text-text-primary">
      <NeonTopBar title={t("title")} />
      <div className="mx-auto max-w-[1160px] px-4 py-8 md:px-8 md:py-10">
        <CompanyCreateBody />
      </div>
    </div>
  );
}
