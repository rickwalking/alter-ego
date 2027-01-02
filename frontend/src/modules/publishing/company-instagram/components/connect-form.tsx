"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import {
  useCheckToken,
  useConnectInstagram,
} from "../hooks/use-company-instagram";
import { errorKey } from "../refusals";
import type { ConnectFormProps, FoundAccountProps } from "../types";

const TOKEN_ID = "instagram-token";
const HINT_ID = "instagram-token-hint";
const ERROR_ID = "instagram-token-error";

/** The account of the token, and the question whether it is the right one. */
function FoundAccount({
  account,
  pending,
  onConnect,
  onOther,
}: Readonly<FoundAccountProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.connect");
  return (
    <div className="flex flex-col items-start gap-3">
      <p role="status" className="text-base">
        {t.rich("found", {
          name: account.account_name,
          b: (chunks) => <strong className="break-all">{chunks}</strong>,
        })}
      </p>
      <div className="flex flex-wrap gap-3">
        <NeonButton
          type="button"
          className="min-h-11"
          loading={pending}
          onClick={onConnect}
        >
          {t("confirm")}
        </NeonButton>
        <NeonButton
          type="button"
          variant="ghost"
          className="min-h-11"
          disabled={pending}
          onClick={onOther}
        >
          {t("other")}
        </NeonButton>
      </div>
    </div>
  );
}

/** One token: checked first, then connected. It is only in this field meanwhile. */
export function ConnectForm({
  onCancel,
  onConnected,
}: Readonly<ConnectFormProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.connect");
  const problems = useTranslations("companyInstagram.problems");
  const [token, setToken] = useState("");
  const check = useCheckToken();
  const connect = useConnectInstagram();
  const error = connect.error ?? check.error;
  const change = (value: string): void => {
    setToken(value);
    check.reset();
    connect.reset();
  };
  const confirm = (accountId: string): void =>
    connect.mutate(
      { token, accountId },
      {
        onSuccess: () => {
          change("");
          onConnected();
        },
      },
    );
  return (
    <form
      method="post"
      className="flex max-w-xl flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault();
        check.mutate(token.trim());
      }}
    >
      <div className="flex flex-col gap-1.5">
        <label htmlFor={TOKEN_ID} className="text-sm font-semibold">
          {t("label")}
        </label>
        <NeonInput
          id={TOKEN_ID}
          type="password"
          autoComplete="off"
          spellCheck={false}
          className="h-11"
          value={token}
          disabled={check.isPending || connect.isPending}
          aria-invalid={error !== null}
          aria-describedby={error ? `${ERROR_ID} ${HINT_ID}` : HINT_ID}
          onChange={(event) => change(event.target.value)}
        />
        <p id={HINT_ID} className="text-sm text-text-muted">
          {t("hint")}
        </p>
      </div>
      {error && (
        <p id={ERROR_ID} role="alert" className="text-sm text-neon-red">
          {problems(errorKey(error))}
        </p>
      )}
      {check.data ? (
        <FoundAccount
          account={check.data}
          pending={connect.isPending}
          onConnect={() => confirm(check.data.account_id)}
          onOther={() => change("")}
        />
      ) : (
        <div className="flex flex-wrap gap-3">
          <NeonButton
            type="submit"
            className="min-h-11"
            loading={check.isPending}
            disabled={token.trim() === ""}
          >
            {t("check")}
          </NeonButton>
          {onCancel && (
            <NeonButton
              type="button"
              variant="ghost"
              className="min-h-11"
              onClick={onCancel}
            >
              {t("cancel")}
            </NeonButton>
          )}
        </div>
      )}
    </form>
  );
}
