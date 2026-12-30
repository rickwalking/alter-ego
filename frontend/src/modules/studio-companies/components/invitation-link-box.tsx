"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import { invitationAddress } from "../lib/address";
import { useShownDay } from "../lib/show";
import type { InvitationLinkBoxProps } from "../types";

/** The link of an invitation, the only time it can be seen. */
export function InvitationLinkBox({
  link,
  studioAddress,
}: Readonly<InvitationLinkBoxProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.link");
  const day = useShownDay();
  const [copied, setCopied] = useState<"yes" | "failed" | null>(null);
  const address = invitationAddress(link.token, studioAddress);
  const copy = (): void => {
    navigator.clipboard.writeText(address).then(
      () => setCopied("yes"),
      () => setCopied("failed"),
    );
  };
  return (
    <section aria-label={t("title")}>
      <h2 className="text-base font-semibold text-text-primary">
        {t("title")}
      </h2>
      <div className="mt-3 flex gap-2">
        <NeonInput
          readOnly
          aria-label={t("label")}
          value={address}
          onFocus={(event) => event.target.select()}
        />
        <NeonButton variant="outline" onClick={copy}>
          {t(copied === "yes" ? "copied" : "copy")}
        </NeonButton>
      </div>
      <p role="status" className="sr-only">
        {copied === "yes" ? t("copied") : ""}
      </p>
      {copied === "failed" && (
        <p role="alert" className="mt-2 text-sm text-neon-red">
          {t("copyFailed")}
        </p>
      )}
      <p className="mt-2 text-sm text-text-muted">
        {t("once", { day: day(link.expires_at) })}
      </p>
    </section>
  );
}
