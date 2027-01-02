"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonModal } from "@/components/molecules/neon-modal";
import type { PictureModalProps, PictureWindowProps } from "../types-picture";
import { PictureDialog } from "./picture-dialog";

/** A dialog about pictures, over the page. */
export function PictureWindow({
  title,
  open,
  size = "wide",
  onClose,
  children,
}: Readonly<PictureWindowProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  return (
    <NeonModal
      open={open}
      size={size}
      onClose={onClose}
      title={title}
      closeLabel={t("close")}
      footer={
        <div className="mt-4 flex justify-end">
          <NeonButton variant="ghost" onClick={onClose}>
            {t("close")}
          </NeonButton>
        </div>
      }
    >
      {children}
    </NeonModal>
  );
}

/** The pictures to choose from; it closes with the choice. */
export function PictureModal({
  title,
  open,
  onClose,
  onKept,
  ...dialog
}: Readonly<PictureModalProps>): React.ReactElement {
  return (
    <PictureWindow title={title} open={open} onClose={onClose}>
      <PictureDialog
        {...dialog}
        onKept={(kept) => {
          onClose();
          onKept(kept);
        }}
      />
    </PictureWindow>
  );
}
