"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { PasswordInput } from "@/components/admin/password-input";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonFormField } from "@/components/molecules/neon-form-field";
import { ASK_AGAIN, EMPTY_ANSWERS, PASSWORD_LENGTH } from "../constants";
import { useSetUp } from "../hooks/use-guest";
import { problemOf } from "../lib/problem";
import type { GuestSetupProps } from "../types";
import { SlideExample } from "./slide-example";
import { StudioFields } from "./studio-fields";

/** The questions and the password of an invited person, with an example beside them. */
export function GuestSetup({
  invitation,
  token,
}: Readonly<GuestSetupProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.guest");
  const id = useId();
  const [answers, setAnswers] = useState({
    ...EMPTY_ANSWERS,
    name: invitation.name,
  });
  const [password, setPassword] = useState("");
  const [tooShort, setTooShort] = useState(false);
  const setUp = useSetUp(token);
  const entering = setUp.isPending || setUp.isSuccess;
  return (
    <div className="grid items-start gap-12 lg:grid-cols-[minmax(0,1fr)_330px] lg:gap-16">
      <form
        method="post"
        className="flex max-w-xl flex-col gap-6"
        onSubmit={(event) => {
          event.preventDefault();
          const short = password.length < PASSWORD_LENGTH.min;
          setTooShort(short);
          if (!short) {
            setUp.mutate({ answers, password });
          }
        }}
      >
        <div>
          <h1 className="text-2xl font-bold text-text-primary">{t("title")}</h1>
          <p className="mt-2 text-text-muted">
            {invitation.invited_by
              ? t("intro", { name: invitation.invited_by })
              : t("introNobody")}
          </p>
        </div>
        <StudioFields
          answers={answers}
          asksAgain={setUp.isError && problemOf(setUp.error) === ASK_AGAIN}
          onChange={setAnswers}
        />
        <NeonFormField
          required={false}
          label={t("password")}
          name={`${id}-password`}
          hint={t("passwordHint", { count: PASSWORD_LENGTH.min })}
          error={
            tooShort
              ? t("passwordHint", { count: PASSWORD_LENGTH.min })
              : undefined
          }
        >
          <PasswordInput
            id={`${id}-password`}
            value={password}
            invalid={tooShort}
            onChange={setPassword}
          />
        </NeonFormField>
        <p className="text-sm text-text-muted">
          {t("signIn", { email: invitation.email })}
        </p>
        {setUp.isError && (
          <p role="alert" className="text-sm text-neon-red">
            {t(`problems.${problemOf(setUp.error)}`)}
          </p>
        )}
        <div>
          <NeonButton type="submit" size="lg" loading={entering}>
            {t("submit")}
          </NeonButton>
        </div>
      </form>
      <aside className="lg:sticky lg:top-8">
        <SlideExample answers={answers} />
      </aside>
    </div>
  );
}
