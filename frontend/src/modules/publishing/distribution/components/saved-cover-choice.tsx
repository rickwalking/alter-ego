"use client";

import { useTranslations } from "next-intl";
import { TEXT_DIM } from "@/constants/neon";
import { useSavedCovers } from "@/modules/publishing/distribution/hooks/use-saved-covers";
import { SavedCoverLibrary } from "./saved-cover-library";
import type { SavedCoverChoiceProps } from "./types";

/** The saved covers for a new carousel: the library, or why there is none. */
export function SavedCoverChoice({
  selectedId,
  onSelect,
}: Readonly<SavedCoverChoiceProps>): React.ReactElement {
  const t = useTranslations("publish.savedCovers");
  const { data, isError, isPending } = useSavedCovers();
  if (isError) {
    return (
      <p role="alert" className="text-xs text-red-400">
        {t("loadFailed")}
      </p>
    );
  }
  if (isPending) {
    return (
      <p role="status" className="text-xs" style={{ color: TEXT_DIM }}>
        {t("loading")}
      </p>
    );
  }
  return (
    <div>
      <p className="mb-3 text-xs" style={{ color: TEXT_DIM }}>
        {t(data.length === 0 ? "empty" : "description")}
      </p>
      <SavedCoverLibrary
        covers={data}
        selectedId={selectedId}
        disabled={false}
        onChoose={onSelect}
        onHidden={(assetId) => {
          if (assetId === selectedId) {
            onSelect("");
          }
        }}
      />
    </div>
  );
}
