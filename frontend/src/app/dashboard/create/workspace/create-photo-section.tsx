"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { API_ENDPOINTS } from "@/constants/api";
import { CREATOR_PHOTO_ACCEPTED_TYPES } from "@/constants/create";
import { BG_CARD, NEON_AMBER, NEON_CYAN, TEXT_MUTED } from "@/constants/neon";
import { firstNonBlank } from "@/lib/utils";
import type { PhotoInUse } from "@/modules/editorial";
import { CreatePhotoDelete } from "./create-photo-delete";
import { sectionCardStyle, sectionHeaderStyle } from "./section-styles";

export interface PhotoOption {
  id: string;
  pose_tag?: string | null;
}

export interface CreatePhotoSectionProps {
  photos: readonly PhotoOption[];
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

/**
 * "Foto do slide 1" for Ponto de Vista decks. Pick a cut-out photo
 * from the library (newest first, the default), delete the selected one, or
 * upload a new one; the prompt field below suggests how to shoot a new one.
 */
export function CreatePhotoSection({
  photos,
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
      {photos.length === 0 ? (
        <p role="note" style={{ fontSize: "12px", color: NEON_AMBER }}>
          {t("empty")}
        </p>
      ) : (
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
                width: "72px",
                height: "90px",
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
                width={72}
                height={90}
                className="h-full w-full object-contain"
                unoptimized
              />
            </button>
          ))}
        </div>
      )}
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
        {uploading ? t("uploading") : t("upload")}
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
