"use client";

import { Check, TriangleAlert } from "lucide-react";
import { useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { cn } from "@/lib/utils";
import { NOT_SAVED, SAVE_STATUS } from "../constants";
import type { SaveSignProps } from "../types-parts";
import { SteadyWords } from "./steady-words";

const ICON = "size-4 shrink-0";
/** Every word the sign can say; the place for it is as wide as the longest. */
const WORDS = [...Object.values(SAVE_STATUS), "draftKept"] as const;

function SignIcon({ status }: Readonly<SaveSignProps>): React.ReactElement {
  if (status === SAVE_STATUS.SAVING) {
    return (
      <NeonSpinner
        size="sm"
        role="presentation"
        aria-hidden="true"
        aria-label={undefined}
        className="shrink-0"
      />
    );
  }
  const Icon = NOT_SAVED.has(status) ? TriangleAlert : Check;
  return <Icon aria-hidden="true" className={ICON} />;
}

function colorOf(status: SaveSignProps["status"]): string {
  if (NOT_SAVED.has(status)) {
    return "text-neon-red";
  }
  return status === SAVE_STATUS.SAVED ? "text-neon-green" : "text-text-muted";
}

/** Whether the changes are saved, in words, colour and a sign that moves meanwhile. */
export function SaveSign({
  status,
}: Readonly<SaveSignProps>): React.ReactElement {
  const t = useTranslations("slideEditor.bar");
  return (
    <div
      className={cn(
        "flex min-w-0 items-center gap-1.5 text-xs font-semibold max-lg:order-2 max-lg:basis-full max-lg:justify-center lg:shrink-0 lg:text-sm",
        colorOf(status),
      )}
    >
      <SignIcon status={status} />
      <div role="status" className="min-w-0">
        <SteadyWords all={[...new Set(WORDS.map((word) => t(word)))]}>
          {t(status)}
        </SteadyWords>
      </div>
    </div>
  );
}
