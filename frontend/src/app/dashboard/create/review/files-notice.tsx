"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import {
  ChannelStatus,
  useMakeFiles,
  type RefreshFilesDeps,
} from "@/modules/publishing";
import type { WaitingFiles } from "./readiness";

interface FilesNoticeProps extends RefreshFilesDeps {
  files: WaitingFiles;
}

/** Why the carousel has no present files, and the way to them. */
export function FilesNotice({
  files,
  ...deps
}: Readonly<FilesNoticeProps>): React.JSX.Element {
  const t = useTranslations("reviewPage.missingFiles");
  const { make, pending, outcome } = useMakeFiles(deps);
  return (
    <section aria-label={t(`${files}.title`)} className="space-y-2.5">
      <h2 className="text-lg font-semibold">{t(`${files}.title`)}</h2>
      <p className="text-sm">{t(`${files}.body`)}</p>
      {files === "making" ? null : (
        <NeonButton
          fullWidth
          loading={pending}
          disabled={pending}
          onClick={() => void make()}
        >
          {t(files === "owed" ? "again" : "make")}
        </NeonButton>
      )}
      {pending ? (
        <ChannelStatus tone="plain">{t("working")}</ChannelStatus>
      ) : null}
      {outcome === "running" || outcome === "failed" ? (
        <ChannelStatus tone={outcome === "failed" ? "bad" : "plain"}>
          {t(outcome)}
        </ChannelStatus>
      ) : null}
    </section>
  );
}
