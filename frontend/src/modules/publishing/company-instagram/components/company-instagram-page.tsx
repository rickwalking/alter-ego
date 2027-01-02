"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { LoadProblem } from "@/components/molecules/load-problem";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { useCompanyInstagram } from "../hooks/use-company-instagram";
import type { ConnectionProps } from "../types";
import { AutomaticPublishing } from "./automatic-publishing";
import { CompanyRefusal } from "./company-refusal";
import { ConnectForm } from "./connect-form";
import { ConnectionFacts } from "./connection-facts";
import { ConnectionWarning } from "./connection-notice";
import { InstagramGuide } from "./instagram-guide";

const SKELETON_HEIGHT = 360;

/** The account with its settings, or the way to one. */
function Connection({
  connection,
}: Readonly<ConnectionProps>): React.ReactElement {
  const t = useTranslations("companyInstagram");
  const [replaces, setReplaces] = useState(false);
  const isOpen = !connection.connected || replaces;
  return (
    <div className="flex max-w-2xl flex-col gap-8">
      {connection.refusal !== null && (
        <div className="flex flex-col items-start gap-2">
          <CompanyRefusal
            code={connection.refusal}
            missing={connection.missing}
          />
        </div>
      )}
      {connection.connected && (
        <>
          <ConnectionWarning connection={connection} />
          <ConnectionFacts
            connection={connection}
            onReplace={() => setReplaces(true)}
          />
        </>
      )}
      {isOpen ? (
        <>
          <InstagramGuide />
          <ConnectForm
            onCancel={replaces ? () => setReplaces(false) : undefined}
            onConnected={() => setReplaces(false)}
          />
        </>
      ) : (
        <AutomaticPublishing connection={connection} />
      )}
      <section
        aria-labelledby="instagram-limits"
        className="flex max-w-[65ch] flex-col gap-2 border-t border-[var(--color-border)] pt-6 text-sm text-text-muted"
      >
        <h2
          id="instagram-limits"
          className="text-lg font-semibold text-text-primary"
        >
          {t("limits.title")}
        </h2>
        <p>{t("limits.posts")}</p>
        <p>{t("limits.slides")}</p>
        <p>{t("limits.pictures")}</p>
      </section>
    </div>
  );
}

/** Where a company connects its own Instagram account. */
export function CompanyInstagramPage(): React.ReactElement {
  const t = useTranslations("companyInstagram");
  const { data, isPending, isFetching, refetch } = useCompanyInstagram();
  return (
    <div className="flex-1 text-text-primary">
      <NeonTopBar title={t("title")} />
      <div className="mx-auto flex max-w-[1160px] flex-col gap-8 px-4 py-8 md:px-8">
        <p className="max-w-[65ch] text-sm text-text-muted">{t("about")}</p>
        {isPending && <NeonSkeleton height={SKELETON_HEIGHT} />}
        {data && <Connection connection={data} />}
        {!data && !isPending && (
          <LoadProblem
            what="companyInstagram"
            retrying={isFetching}
            onRetry={() => void refetch()}
          />
        )}
      </div>
    </div>
  );
}
