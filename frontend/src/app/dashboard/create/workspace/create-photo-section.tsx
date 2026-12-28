"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  LoadingRegion,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { API_ENDPOINTS } from "@/constants/api";
import { CREATOR_PHOTO_ACCEPTED_TYPES } from "@/constants/create";
import { BG_CARD, NEON_AMBER, NEON_CYAN, TEXT_MUTED } from "@/constants/neon";
import { firstNonBlank } from "@/lib/utils";
import type { PhotoInUse } from "@/modules/editorial";
import { CreatePhotoDelete } from "./create-photo-delete";
import { sectionCardStyle, sectionHeaderStyle } from "./section-styles";

const PHOTO_WIDTH = 72;
const PHOTO_HEIGHT = 90;
const PHOTO_COUNT = 4;

export interface PhotoOption {
  id: string;
  pose_tag?: string | null;
}

export interface CreatePhotoSectionProps {
  photos: readonly PhotoOption[];
  /** The library is still on its way. */
  loading?: boolean;
  loadFailed?: boolean;
  selectedId: string;
  onSelect: (id: string) => void;
  onUpload: (file: File) => void;
  uploading: boolean;
  uploadFailed: boolean;
  onDelete: (photoId: string) => void;
  deleting: boolean;
  deleteBlockedBy: PhotoInUse | null;
  deleteFailed: boolean;
  /** The prompt field for a new cover photo, under the library. */
  promptField?: React.ReactNode;
}

type PhotoLibraryProps = Pick<
  CreatePhotoSectionProps,
  "photos" | "selectedId" | "onSelect" | "loading" | "loadFailed"
>;

/** The photos to choose from, or why there are none to see. */
function PhotoLibrary({
  photos,
  selectedId,
  onSelect,
  loading,
  loadFailed,
}: Readonly<PhotoLibraryProps>): React.ReactElement {
  const t = useTranslations("create.photo");
  if (loading) {
    return (
      <LoadingRegion what="photos" className="flex flex-wrap gap-2.5">
        <SkeletonRepeat count={PHOTO_COUNT}>
          <NeonSkeleton
            className="rounded-md"
            height={PHOTO_HEIGHT}
            width={PHOTO_WIDTH}
          />
        </SkeletonRepeat>
      </LoadingRegion>
    );
  }
  if (loadFailed) {
    return (
      <p role="alert" className="text-xs text-red-400">
        {t("loadFailed")}
      </p>
    );
  }
  if (photos.length === 0) {
    return (
      <p role="note" style={{ fontSize: "12px", color: NEON_AMBER }}>
        {t("empty")}
      </p>
    );
  }
  return (
    <div
      role="radiogroup"
      aria-label={t("title")}
      className="flex flex-wrap gap-2.5"
    >
      {photos.map((photo) => (
        <button
          key={photo.id}
          type="button"
          role="radio"
          aria-checked={photo.id === selectedId}
          aria-label={firstNonBlank([photo.pose_tag, t("photoLabel")])}
          onClick={() => onSelect(photo.id)}
          style={{
            width: PHOTO_WIDTH,
            height: PHOTO_HEIGHT,
            borderRadius: "6px",
            background: BG_CARD,
            border:
              photo.id === selectedId
                ? `2px solid ${NEON_CYAN}`
                : "1px solid rgb(var(--rgb-fg) / 0.08)",
            padding: 0,
            overflow: "hidden",
            cursor: "pointer",
          }}
        >
          <Image
            src={API_ENDPOINTS.CREATOR_ASSET_IMAGE(photo.id)}
            alt={firstNonBlank([photo.pose_tag, t("photoLabel")])}
            width={PHOTO_WIDTH}
            height={PHOTO_HEIGHT}
            className="h-full w-full object-contain"
            unoptimized
          />
        </button>
      ))}
    </div>
  );
}

/**
 * "Foto do slide 1" for Ponto de Vista decks. Pick a cut-out photo
 * from the library (newest first, the default), delete the selected one, or
 * upload a new one; the prompt field below suggests how to shoot a new one.
 */
export function CreatePhotoSection({
  photos,
  loading,
  loadFailed,
  selectedId,
  onSelect,
  onUpload,
  uploading,
  uploadFailed,
  onDelete,
  deleting,
  deleteBlockedBy,
  deleteFailed,
  promptField,
}: Readonly<CreatePhotoSectionProps>): React.ReactElement {
  const t = useTranslations("create.photo");
  return (
    <div style={sectionCardStyle}>
      <div style={sectionHeaderStyle}>{t("title")}</div>
      <p style={{ fontSize: "11px", color: TEXT_MUTED, marginBottom: "10px" }}>
        {t("hint")}
      </p>
      <PhotoLibrary
        photos={photos}
        selectedId={selectedId}
        onSelect={onSelect}
        loading={loading}
        loadFailed={loadFailed}
      />
      <CreatePhotoDelete
        selectedId={photos.some((p) => p.id === selectedId) ? selectedId : ""}
        onDelete={onDelete}
        deleting={deleting}
        blockedBy={deleteBlockedBy}
        failed={deleteFailed}
      />
      <label
        style={{
          display: "block",
          marginTop: "12px",
          fontSize: "12px",
          color: TEXT_MUTED,
        }}
      >
        <span role={uploading ? "status" : undefined}>
          {uploading ? t("uploading") : t("upload")}
        </span>
        <input
          type="file"
          accept={CREATOR_PHOTO_ACCEPTED_TYPES}
          disabled={uploading}
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) {
              onUpload(file);
            }
          }}
          style={{ display: "block", marginTop: "6px" }}
        />
      </label>
      {uploadFailed && (
        <p role="alert" className="text-red-400" style={{ fontSize: "12px" }}>
          {t("uploadFailed")}
        </p>
      )}
      {promptField && <div className="mt-3.5">{promptField}</div>}
    </div>
  );
}
