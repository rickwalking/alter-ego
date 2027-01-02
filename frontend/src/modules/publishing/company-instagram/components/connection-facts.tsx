"use client";

import { useState } from "react";
import { useFormatter, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonConfirmDialog } from "@/components/molecules/neon-confirm-dialog";
import { useDisconnectInstagram } from "../hooks/use-company-instagram";
import type { ConnectedProps } from "../types";

/** The connected account, who connected it, and the ways to change that. */
export function ConnectionFacts({
  connection,
  onReplace,
}: Readonly<ConnectedProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.connection");
  const format = useFormatter();
  const [asks, setAsks] = useState(false);
  const disconnect = useDisconnectInstagram();
  const day = (moment: string | null): string =>
    moment ? format.dateTime(new Date(moment), { dateStyle: "long" }) : "";
  return (
    <section
      aria-labelledby="instagram-account"
      className="flex flex-col gap-3"
    >
      <p className="text-sm text-text-muted">{t("title")}</p>
      <h2
        id="instagram-account"
        className="break-all text-xl font-semibold leading-tight"
      >
        @{connection.account_name}
      </h2>
      <p className="text-sm">
        {t("by", {
          name: connection.connected_by ?? "",
          day: day(connection.connected_at),
        })}
      </p>
      {connection.problem === null && (
        <p className="text-sm text-text-muted">
          {t("until", { day: day(connection.expires_at) })}
        </p>
      )}
      <div className="flex flex-wrap gap-3 pt-1">
        <NeonButton variant="outline" className="min-h-11" onClick={onReplace}>
          {t("replace")}
        </NeonButton>
        <NeonButton
          variant="ghost"
          className="min-h-11"
          onClick={() => setAsks(true)}
        >
          {t("disconnect")}
        </NeonButton>
      </div>
      {asks && (
        <NeonConfirmDialog
          title={t("question")}
          body={t("consequence", { name: connection.account_name ?? "" })}
          confirmLabel={t("disconnect")}
          cancelLabel={t("keep")}
          errorFallback={t("failed")}
          onConfirm={() => disconnect.mutateAsync()}
          onClose={() => setAsks(false)}
        />
      )}
    </section>
  );
}
