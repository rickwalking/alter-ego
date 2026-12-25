"use client";

import { useTranslations } from "next-intl";
import { TEXT_DIM } from "@/constants/neon";
import { useSavedCovers } from "@/modules/publishing/distribution/hooks/use-saved-covers";
import { SavedCoverLibrary } from "./saved-cover-library";
import type { SavedCoverOptionsProps } from "./types";

/**
 * The saved covers a finished carousel may take. ``allowed`` comes from the
 * carousel's own options, so a cover the carousel may not use is never shown.
 * Nothing is rendered when there is none.
 */
export function SavedCoverOptions({
  allowed,
  currentAssetId,
  disabled,
  onChoose,
}: Readonly<SavedCoverOptionsProps>): React.ReactElement | null {
  const t = useTranslations("publish.savedCovers");
  const { data } = useSavedCovers();
  if (allowed.length === 0 || data === undefined) {
    return null;
  }
  const ids = new Set(allowed.map((option) => option.asset_id));
  return (
    <div className="mt-4 border-t border-white/10 pt-3">
      <h4 className="mb-1 text-xs font-semibold">{t("title")}</h4>
      <p className="mb-3 text-xs" style={{ color: TEXT_DIM }}>
        {t("description")}
      </p>
      <SavedCoverLibrary
        covers={data.filter((cover) => ids.has(cover.asset_id))}
        selectedId={currentAssetId}
        disabled={disabled}
        onChoose={onChoose}
      />
    </div>
  );
}
