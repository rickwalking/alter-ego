"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { NeonConfirmDialog } from "@/components/molecules/neon-confirm-dialog";
import type { ConfirmPublicationProps } from "../types";

const COVER_WIDTH = 96;
const COVER_HEIGHT = 120;

/** Asks before a carousel becomes public, and shows what goes out and where. */
export function ConfirmPublication({
  account,
  cover,
  caption,
  onConfirm,
  onClose,
}: Readonly<ConfirmPublicationProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.confirm");
  const problems = useTranslations("companyInstagram.problems");
  return (
    <NeonConfirmDialog
      title={t("title", { name: account })}
      body={
        <>
          <span className="flex gap-4">
            {cover && (
              <Image
                unoptimized
                width={COVER_WIDTH}
                height={COVER_HEIGHT}
                src={cover}
                alt={t("cover")}
                className="aspect-[4/5] w-24 shrink-0 rounded object-cover"
              />
            )}
            <span className="line-clamp-5 min-w-0 self-start whitespace-pre-line break-words text-text-primary">
              {caption}
            </span>
          </span>
          <span className="mt-4 block">{t("consequence")}</span>
        </>
      }
      confirmLabel={t("yes")}
      cancelLabel={t("no")}
      errorFallback={problems("unknown")}
      onConfirm={() => {
        onConfirm();
        return Promise.resolve();
      }}
      onClose={onClose}
    />
  );
}
