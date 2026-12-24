"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { useCompanyChoices } from "@/modules/business-profile";
import {
  DIALOG_MUTED_TEXT_CLASS,
  FIELD_INPUT_CLASS,
  FIELD_LABEL_CLASS,
} from "./user-dialog-parts";

/** The option value of the installation's own studio. */
const OWN_STUDIO = "";

interface UserCompanySelectProps {
  /** Key of the chosen company, or an empty string for the own studio. */
  value: string;
  onChange: (company: string) => void;
}

/**
 * Which studio a new user works in. The first choice of the API is the
 * installation's own, the default. A company is chosen once: it cannot be
 * changed after the user is created, and the hint says so.
 */
export function UserCompanySelect({
  value,
  onChange,
}: Readonly<UserCompanySelectProps>): React.ReactElement {
  const t = useTranslations("admin");
  const selectId = useId();
  const hintId = useId();
  const { data: choices = [], isError } = useCompanyChoices();
  const [own, ...companies] = choices;
  return (
    <div>
      <label htmlFor={selectId} className={FIELD_LABEL_CLASS}>
        {t("companyLabel")}
      </label>
      <select
        id={selectId}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-describedby={hintId}
        className={FIELD_INPUT_CLASS}
      >
        <option value={OWN_STUDIO}>
          {own?.display_name ?? t("ownStudio")}
        </option>
        {companies.map((company) => (
          <option key={company.key} value={company.key}>
            {company.display_name}
          </option>
        ))}
      </select>
      <p id={hintId} className={`mt-1 ${DIALOG_MUTED_TEXT_CLASS}`}>
        {isError ? t("companiesUnavailable") : t("companyHint")}
      </p>
    </div>
  );
}

function CompanyName({
  company,
}: Readonly<{ company: string }>): React.ReactElement {
  const { data: choices = [] } = useCompanyChoices();
  const known = choices.find((choice) => choice.key === company);
  return <span>{known?.display_name ?? company}</span>;
}

/** The company a listed user works for; nothing for the owner's own users. */
export function UserCompany({
  company,
}: Readonly<{ company?: string | null }>): React.ReactElement | null {
  return company ? <CompanyName company={company} /> : null;
}
