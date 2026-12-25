"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { CoverRefused } from "@/app/dashboard/create/use-create-with-cover";

export interface CoverRefusedNoticeProps {
  refused: CoverRefused;
  onOpen: (projectId: string) => void;
}

/** The carousel exists, its new cover does not: why, and the way on. */
export function CoverRefusedNotice({
  refused,
  onOpen,
}: Readonly<CoverRefusedNoticeProps>): React.ReactElement {
  const t = useTranslations("create.cover");
  return (
    <div role="alert" className="flex flex-col gap-3 text-sm">
      <p>{t("refused", { reason: refused.reason })}</p>
      <NeonButton onClick={() => onOpen(refused.projectId)}>
        {t("open")}
      </NeonButton>
    </div>
  );
}
