"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonModal } from "@/components/molecules/neon-modal";
import type { PictureModalProps } from "../types-picture";
import { PictureDialog } from "./picture-dialog";

/** The pictures to choose from, over the page; it closes with the choice. */
export function PictureModal({
  title,
  open,
  onClose,
  onKept,
  ...dialog
}: Readonly<PictureModalProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice");
  return (
    <NeonModal
      open={open}
      size="wide"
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
      <PictureDialog
        {...dialog}
        onKept={(kept) => {
          onClose();
          onKept(kept);
        }}
      />
    </NeonModal>
  );
}
