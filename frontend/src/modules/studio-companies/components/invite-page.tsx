"use client";

import { useState } from "react";
import Link from "next/link";
import { useTranslations } from "next-intl";
import { NeonButton, neonButtonVariants } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import { NeonSelect } from "@/components/atoms/neon-select";
import { NeonFormField } from "@/components/molecules/neon-form-field";
import { ADMIN_COMPANIES_PATH } from "@/constants/admin-companies";
import { ANSWER_LENGTH, LIMITS_PRESETS } from "../constants";
import { useInvite } from "../hooks/use-companies";
import { problemOf } from "../lib/problem";
import type { CompaniesPageProps, LimitsPreset, NewInvitation } from "../types";
import { InvitationLinkBox } from "./invitation-link-box";
import { LimitFields } from "./limit-fields";

const PRESETS = Object.keys(LIMITS_PRESETS) as LimitsPreset[];
const ONE_BY_ONE = "own";

const NEW_INVITATION: NewInvitation = {
  name: "",
  email: "",
  limits: LIMITS_PRESETS.test,
};

/** Which limits the studio starts with: a ready set, or each one chosen. */
function StartingLimits({
  invitation,
  onChange,
}: Readonly<{
  invitation: NewInvitation;
  onChange: (invitation: NewInvitation) => void;
}>): React.ReactElement {
  const t = useTranslations("studioCompanies.invite");
  const [chosen, setChosen] = useState<LimitsPreset | typeof ONE_BY_ONE>(
    "test",
  );
  return (
    <div>
      <NeonFormField required={false} label={t("limits")} name="limits">
        <NeonSelect
          id="limits"
          value={chosen}
          onChange={({ target }) => {
            const next =
              PRESETS.find((preset) => preset === target.value) ?? ONE_BY_ONE;
            setChosen(next);
            if (next !== ONE_BY_ONE) {
              onChange({ ...invitation, limits: LIMITS_PRESETS[next] });
            }
          }}
        >
          {PRESETS.map((preset) => (
            <option key={preset} value={preset}>
              {t(`presets.${preset}`, {
                carousels: LIMITS_PRESETS[preset].carousels_per_day ?? 0,
                images: LIMITS_PRESETS[preset].images_per_day ?? 0,
                requests: LIMITS_PRESETS[preset].requests_per_day ?? 0,
              })}
            </option>
          ))}
          <option value={ONE_BY_ONE}>{t("presets.own")}</option>
        </NeonSelect>
      </NeonFormField>
      {chosen === ONE_BY_ONE && (
        <div className="mt-6">
          <LimitFields
            limits={invitation.limits}
            onChange={(limits) => onChange({ ...invitation, limits })}
          />
        </div>
      )}
    </div>
  );
}

/** The owner makes an invitation and gets its link to send. */
export function InvitePage({
  studioAddress,
}: Readonly<CompaniesPageProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.invite");
  const [invitation, setInvitation] = useState(NEW_INVITATION);
  const invite = useInvite();
  return (
    <div className="mx-auto max-w-5xl">
      <h1 className="text-2xl font-bold text-text-primary">{t("title")}</h1>
      <p className="mt-1 mb-8 max-w-prose text-sm text-text-muted">
        {t("intro")}
      </p>
      <div className="grid items-start gap-10 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <form
          method="post"
          className="flex max-w-xl flex-col gap-6"
          onSubmit={(event) => {
            event.preventDefault();
            invite.mutate(invitation);
          }}
        >
          <NeonFormField
            required={false}
            label={t("name")}
            name="name"
            hint={t("nameHint")}
          >
            <NeonInput
              id="name"
              required
              minLength={ANSWER_LENGTH.name.min}
              maxLength={ANSWER_LENGTH.name.max}
              value={invitation.name}
              onChange={({ target }) =>
                setInvitation({ ...invitation, name: target.value })
              }
            />
          </NeonFormField>
          <NeonFormField
            required={false}
            label={t("email")}
            name="email"
            hint={t("emailHint")}
          >
            <NeonInput
              id="email"
              type="email"
              required
              autoComplete="off"
              placeholder={t("emailExample")}
              value={invitation.email}
              onChange={({ target }) =>
                setInvitation({ ...invitation, email: target.value })
              }
            />
          </NeonFormField>
          <StartingLimits invitation={invitation} onChange={setInvitation} />
          {invite.isError && (
            <p role="alert" className="text-sm text-neon-red">
              {t(`problems.${problemOf(invite.error)}`)}
            </p>
          )}
          <div className="flex flex-wrap gap-3">
            <NeonButton type="submit" loading={invite.isPending}>
              {t("submit")}
            </NeonButton>
            <Link
              href={ADMIN_COMPANIES_PATH}
              className={neonButtonVariants({ variant: "ghost" })}
            >
              {t("back")}
            </Link>
          </div>
        </form>
        <div role="status">
          {invite.data && (
            <div className="rounded-lg bg-bg-card p-6">
              <InvitationLinkBox
                link={invite.data}
                studioAddress={studioAddress}
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
