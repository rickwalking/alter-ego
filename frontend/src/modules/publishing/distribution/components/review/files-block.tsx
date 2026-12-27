"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { neonButtonVariants } from "@/components/atoms/neon-button";
import { usePersonalDeployment } from "@/components/providers";
import { useRefreshFiles } from "@/modules/publishing/distribution/hooks/use-refresh-files";
import {
  downloadSlidesZip,
  personalArchiveName,
  portableArchiveName,
} from "@/modules/publishing/distribution/lib/download-slides-zip";
import { ChannelBlock, ChannelStatus, TextButton } from "./channel-block";
import type { FilesBlockProps } from "./types";

/** The pictures and PDFs of the carousel, to download or to make again. */
export function FilesBlock({
  projectId,
  title,
  slideUrls,
  pdfHrefs,
  main,
  onRebuilt,
  onStale,
  children,
}: Readonly<FilesBlockProps>): React.ReactElement {
  const t = useTranslations("reviewPage.files");
  const archiveName = usePersonalDeployment()
    ? personalArchiveName
    : portableArchiveName;
  const [downloading, setDownloading] = useState(false);
  const files = useRefreshFiles({ projectId, onRebuilt, onStale });
  const download = async (): Promise<void> => {
    setDownloading(true);
    try {
      await downloadSlidesZip(slideUrls, archiveName(title));
    } finally {
      setDownloading(false);
    }
  };
  return (
    <ChannelBlock
      title={t("title")}
      hint={t("hint", { count: slideUrls.length })}
    >
      <div className="flex flex-wrap gap-2">
        <a
          href={pdfHrefs.pt}
          target="_blank"
          rel="noopener"
          className={neonButtonVariants({
            variant: main ? "primary" : "outline",
          })}
        >
          {t("pdfPt")}
        </a>
        <a
          href={pdfHrefs.en}
          target="_blank"
          rel="noopener"
          className={neonButtonVariants({ variant: "outline" })}
        >
          {t("pdfEn")}
        </a>
      </div>
      <div className="flex flex-wrap gap-4">
        <TextButton onClick={() => void download()} disabled={downloading}>
          {t(downloading ? "downloading" : "download")}
        </TextButton>
        <TextButton
          onClick={() => void files.refresh()}
          disabled={files.pending}
        >
          {t(files.pending ? "refreshing" : "refresh")}
        </TextButton>
      </div>
      {files.outcome === "idle" ? null : (
        <ChannelStatus tone={files.outcome === "failed" ? "bad" : "plain"}>
          {t(`outcomes.${files.outcome}`)}
        </ChannelStatus>
      )}
      {children}
    </ChannelBlock>
  );
}
