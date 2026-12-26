"use client";

import { useTranslations } from "next-intl";
import { TEXT_DIM } from "@/constants/neon";
import type { SavedCoverLoadStateProps } from "./types";

/** What stands in for the saved covers while there is no list to show. */
export function SavedCoverLoadState({
  failed,
}: Readonly<SavedCoverLoadStateProps>): React.ReactElement {
  const t = useTranslations("publish.savedCovers");
  if (failed) {
    return (
      <p role="alert" className="text-xs text-red-400">
        {t("loadFailed")}
      </p>
    );
  }
  return (
    <p role="status" className="text-xs" style={{ color: TEXT_DIM }}>
      {t("loading")}
    </p>
  );
}
