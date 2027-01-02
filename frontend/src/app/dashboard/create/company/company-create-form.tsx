"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { createErrorMessage } from "@/app/dashboard/create/create-error-message";
import { NO_COMPLIANCE } from "@/constants/create";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { useDeployment } from "@/components/providers";
import { useCreateCarousel } from "@/modules/editorial";
import { AutopilotDefaultSwitch } from "@/modules/studio-team";
import type { BusinessProfile } from "@/schemas/business-profile";
import {
  canCreate,
  companyCreateRequest,
  companyModes,
  initialCompanyForm,
  type CompanyForm,
} from "./company-form";
import { CompanyCoverField } from "./company-cover-field";
import { CompanyDesignField } from "./company-design-field";
import { CompanyDocumentsField } from "./company-documents-field";
import { CompanyModeField } from "./company-mode-field";
import { CompanyPicturesField } from "./company-pictures-field";
import { CompanyProfileFacts } from "./company-profile-facts";
import { CompanyRubricField } from "./company-rubric-field";
import { CompanyTextField } from "./company-text-field";

interface CompanyFormController {
  form: CompanyForm;
  error: string | null;
  isPending: boolean;
  change: (patch: Partial<CompanyForm>) => void;
  submit: () => Promise<void>;
}

function useCompanyForm(profile: BusinessProfile): CompanyFormController {
  const router = useRouter();
  const t = useTranslations("create");
  const createCarousel = useCreateCarousel();
  const [opening, startOpening] = useTransition();
  const [form, setForm] = useState(() => initialCompanyForm(profile));
  const [error, setError] = useState<string | null>(null);
  const submit = async (): Promise<void> => {
    setError(null);
    try {
      const project = await createCarousel.mutateAsync(
        companyCreateRequest(form),
      );
      startOpening(() => {
        router.push(DASHBOARD_ROUTES.CREATE_WORKSPACE(project.id));
      });
    } catch (err) {
      setError(createErrorMessage(err, t));
    }
  };
  return {
    form,
    error,
    isPending: createCarousel.isPending || opening,
    change: (patch) => {
      setForm((prev) => ({ ...prev, ...patch }));
      setError(null);
    },
    submit,
  };
}

/** Topic, audience and format; the rest is shown as coming from the profile. */
export function CompanyCreateForm({
  profile,
}: Readonly<{ profile: BusinessProfile }>): React.ReactElement {
  const t = useTranslations("companyCreate");
  const { company } = useDeployment();
  const ownText =
    profile.compliance === NO_COMPLIANCE
      ? "publicationOwn"
      : "publicationChecked";
  const { form, error, isPending, change, submit } = useCompanyForm(profile);
  return (
    <form
      className="flex flex-col gap-8"
      onSubmit={(event) => {
        event.preventDefault();
        void submit();
      }}
    >
      <CompanyTextField
        name="topic"
        label={t("topicLabel")}
        hint={t("topicHint")}
        value={form.topic}
        onChange={(topic) => change({ topic })}
      />
      <CompanyModeField
        modes={companyModes(profile)}
        value={form.mode}
        onChange={(mode) => change({ mode })}
      />
      <CompanyTextField
        name="audience"
        label={t("audienceLabel")}
        hint={t("audienceHint")}
        value={form.audience}
        onChange={(audience) => change({ audience })}
      />
      <CompanyDesignField
        value={form.design}
        onChange={(design) => change({ design })}
      />
      <CompanyPicturesField
        design={form.design}
        value={form.pictures}
        onChange={(pictures) => change({ pictures })}
      />
      <CompanyCoverField
        value={form.cover}
        onChange={(cover) => change({ cover })}
      />
      {company === null ? null : (
        <>
          <CompanyDocumentsField
            value={form.documents}
            onChange={(documents) => change({ documents })}
          />
          <CompanyRubricField
            value={form.rubric}
            onChange={(rubric) => change({ rubric })}
          />
        </>
      )}
      <CompanyProfileFacts profile={profile} design={form.design} />
      <AutopilotDefaultSwitch />
      {error && (
        <p role="alert" className="text-sm text-neon-red">
          {error}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
        <NeonButton
          type="submit"
          size="lg"
          loading={isPending}
          disabled={!canCreate(form)}
        >
          {t("submit")}
        </NeonButton>
        {!profile.publication_enabled && (
          <p className="max-w-[38ch] text-sm text-text-muted">
            {t(company === null ? "publicationOff" : ownText)}
          </p>
        )}
      </div>
    </form>
  );
}
