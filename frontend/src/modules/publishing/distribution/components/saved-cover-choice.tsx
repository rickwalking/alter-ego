"use client";

import { useTranslations } from "next-intl";
import { TEXT_DIM } from "@/constants/neon";
import { useSavedCovers } from "@/modules/publishing/distribution/hooks/use-saved-covers";
import { SavedCoverLibrary } from "./saved-cover-library";
import { SavedCoverLoadState } from "./saved-cover-load-state";
import type { SavedCoverChoiceProps } from "./types";

/** The saved covers for a new carousel: the library, or why there is none. */
export function SavedCoverChoice({
  selectedId,
  onSelect,
}: Readonly<SavedCoverChoiceProps>): React.ReactElement {
  const t = useTranslations("publish.savedCovers");
  const { data, isError } = useSavedCovers();
  if (data === undefined) {
    return <SavedCoverLoadState failed={isError} />;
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
