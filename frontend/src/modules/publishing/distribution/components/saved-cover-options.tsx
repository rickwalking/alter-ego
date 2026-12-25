"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { TEXT_DIM } from "@/constants/neon";
import { useSavedCovers } from "@/modules/publishing/distribution/hooks/use-saved-covers";
import { SavedCoverLibrary } from "./saved-cover-library";
import { SavedCoverLoadState } from "./saved-cover-load-state";
import type { SavedCoverOptionsProps } from "./types";

/**
 * The saved covers a finished carousel may take. ``allowed`` comes from the
 * carousel's own options, so a cover the carousel may not use is never shown.
 * Nothing is rendered when there is none, or none is in the reader's own library
 * (an administrator on someone else's carousel); after a "Hide" the block stays,
 * because it holds the undo.
 */
export function SavedCoverOptions({
  allowed,
  currentAssetId,
  disabled,
  onChoose,
}: Readonly<SavedCoverOptionsProps>): React.ReactElement | null {
  const t = useTranslations("publish.savedCovers");
  const { data, isError } = useSavedCovers();
  const [hasHidden, setHasHidden] = useState(false);
  const ids = new Set(allowed.map((option) => option.asset_id));
  const covers = data?.filter((cover) => ids.has(cover.asset_id));
  const isEmpty = allowed.length === 0 || covers?.length === 0;
  if (isEmpty && !hasHidden) {
    return null;
  }
  return (
    <div className="mt-4 border-t border-white/10 pt-3">
      <h4 className="mb-1 text-xs font-semibold">{t("title")}</h4>
      <p className="mb-3 text-xs" style={{ color: TEXT_DIM }}>
        {t("description")}
      </p>
      {covers === undefined ? (
        <SavedCoverLoadState failed={isError} />
      ) : (
        <SavedCoverLibrary
          covers={covers}
          selectedId={currentAssetId}
          disabled={disabled}
          onChoose={onChoose}
          onHidden={() => setHasHidden(true)}
        />
      )}
    </div>
  );
}
