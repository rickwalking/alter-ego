"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { ANSWER_LENGTH, INSURANCE_FACTS, NO_INSURANCE } from "../constants";
import type { InsuranceFactsProps, InsuranceFieldsProps } from "../types";
import { TextAnswer } from "./text-answer";

const REGISTRATION = "registration";
const WITH_DIGITS = String.raw`.*\d{3}.*`;
const SELLS = [true, false] as const;

/** What the rules for insurance need to know. Whatever is open only stops publishing. */
function InsuranceFacts({
  insurance,
  onChange,
}: Readonly<InsuranceFactsProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.insurance");
  const id = useId();
  return (
    <div className="mt-4 flex flex-col gap-4">
      <p className="text-sm text-text-muted">{t("rules")}</p>
      {INSURANCE_FACTS.map((fact) => (
        <TextAnswer
          key={fact}
          id={`${id}-${fact}`}
          label={t(`facts.${fact}`)}
          hint={fact === REGISTRATION ? t("registrationHint") : undefined}
          value={insurance[fact] ?? ""}
          length={
            fact === REGISTRATION
              ? ANSWER_LENGTH.registration
              : ANSWER_LENGTH.fact
          }
          pattern={fact === REGISTRATION ? WITH_DIGITS : undefined}
          required={false}
          onChange={(value) =>
            onChange({ ...insurance, [fact]: value.trim() ? value : null })
          }
        />
      ))}
    </div>
  );
}

/** Whether the studio sells or advertises insurance; nothing is chosen beforehand. */
export function InsuranceFields({
  insurance,
  asksAgain,
  onChange,
}: Readonly<InsuranceFieldsProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.insurance");
  const name = useId();
  const isFirstNo = insurance?.sells === false && !insurance.asked_again;
  const answer = asksAgain && isFirstNo ? undefined : insurance?.sells;
  return (
    <fieldset>
      <legend className="text-sm font-semibold">{t("question")}</legend>
      {asksAgain ? (
        <p role="alert" className="mt-2 max-w-prose text-sm text-neon-amber">
          {t("again")}
        </p>
      ) : (
        <p className="mt-1 text-sm text-text-muted">{t("hint")}</p>
      )}
      <div className="mt-2 flex flex-col">
        {SELLS.map((sells) => (
          <label
            key={String(sells)}
            className="-mx-3 flex min-h-11 cursor-pointer items-center gap-3 rounded-md px-3 hover:bg-bg-elevated has-checked:bg-bg-elevated"
          >
            <input
              type="radio"
              name={name}
              required
              checked={answer === sells}
              onChange={() =>
                onChange({
                  ...NO_INSURANCE,
                  ...insurance,
                  sells,
                  asked_again: !sells && asksAgain,
                })
              }
              className="h-4 w-4 accent-neon-cyan"
            />
            {t(sells ? "yes" : "no")}
          </label>
        ))}
      </div>
      {insurance?.sells && (
        <InsuranceFacts insurance={insurance} onChange={onChange} />
      )}
    </fieldset>
  );
}
