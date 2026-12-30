"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonConfirmDialog } from "@/components/molecules/neon-confirm-dialog";
import {
  useRenewInvitation,
  useWithdrawInvitation,
} from "../hooks/use-companies";
import { useShownDay } from "../lib/show";
import type { WaitingRowProps } from "../types";
import { PaletteMark } from "./company-row";
import { InvitationLinkBox } from "./invitation-link-box";

/** Somebody who was invited and did not come in yet. */
export function WaitingRow({
  waiting,
  studioAddress,
}: Readonly<WaitingRowProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.waiting");
  const day = useShownDay();
  const [openedAt] = useState(() => Date.now());
  const [withdrawing, setWithdrawing] = useState(false);
  const renew = useRenewInvitation(waiting.key);
  const withdraw = useWithdrawInvitation(waiting.key);
  const { name, email, created_at, expires_at } = waiting;
  const isOver = Date.parse(expires_at) <= openedAt;
  return (
    <li className="border-t border-[rgb(var(--rgb-fg)/0.1)] py-5 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-4">
        <div className="flex min-w-0 items-center gap-3">
          <PaletteMark palette={[]} />
          <div className="min-w-0">
            <strong className="block font-semibold break-words">{name}</strong>
            <span className="block text-xs break-words text-text-muted">
              {email}
            </span>
          </div>
        </div>
        <p className={isOver ? "text-neon-amber" : "text-text-muted"}>
          {isOver
            ? t("over", { day: day(expires_at) })
            : t("open", { from: day(created_at), to: day(expires_at) })}
        </p>
        <div className="flex flex-wrap gap-2">
          <NeonButton
            variant="ghost"
            aria-label={t("withdrawOf", { name })}
            onClick={() => setWithdrawing(true)}
          >
            {t("withdraw")}
          </NeonButton>
          <NeonButton
            variant="outline"
            aria-label={t("renewOf", { name })}
            loading={renew.isPending}
            onClick={() => renew.mutate()}
          >
            {t("renew")}
          </NeonButton>
        </div>
      </div>
      {renew.isError && (
        <p role="alert" className="mt-3 text-neon-red">
          {t("failed")}
        </p>
      )}
      {renew.data && (
        <div className="mt-5 max-w-xl">
          <InvitationLinkBox link={renew.data} studioAddress={studioAddress} />
        </div>
      )}
      {withdrawing && (
        <NeonConfirmDialog
          title={t("withdrawTitle", { name })}
          body={t("withdrawBody")}
          confirmLabel={t("withdraw")}
          cancelLabel={t("keep")}
          errorFallback={t("failed")}
          onConfirm={() => withdraw().then(() => setWithdrawing(false))}
          onClose={() => setWithdrawing(false)}
        />
      )}
    </li>
  );
}
