"use client";

import { useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { ARCHIVE_REFUSAL, WORKFLOW_API } from "@/constants/workflow";
import { NEON_RED, TEXT, TEXT_DIM } from "@/constants/neon";
import { cn } from "@/lib/utils";
import type { BusyMenuItemProps, CardArchiveMenuItemsProps } from "./types";

const MENU_ITEM_CLASS =
  "block w-full rounded px-3 py-2 text-left text-sm transition-colors hover:bg-neon-cyan-dim focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-neon-cyan disabled:cursor-not-allowed disabled:opacity-60";

const MENU_ITEM_DISABLED_CLASS = `${MENU_ITEM_CLASS} text-xs`;

const MENU_ITEM_DANGER_CLASS = `${MENU_ITEM_CLASS} font-semibold text-neon-red`;
const MENU_ITEM_SECONDARY_CLASS = `${MENU_ITEM_CLASS} text-white/80`;

const REFUSAL_REASON = {
  [ARCHIVE_REFUSAL.IN_PROGRESS]: "inProgress",
  [ARCHIVE_REFUSAL.AUTOPILOT]: "autopilot",
} as const;

/** A menu item that shows its work and cannot be pressed meanwhile. */
function BusyMenuItem({
  className,
  busy,
  onClick,
  children,
}: Readonly<BusyMenuItemProps>): React.ReactElement {
  return (
    <button
      type="button"
      role="menuitem"
      className={cn(className, "flex items-center gap-2")}
      disabled={busy}
      aria-busy={busy}
      onClick={onClick}
    >
      {busy && <NeonSpinner size="sm" aria-hidden="true" />}
      {children}
    </button>
  );
}

/**
 * The content of a card's overflow menu: "Restaurar" on the archived board,
 * the refusal reason as disabled text, or "Arquivar" with the confirmation
 * step. Failures are announced with role="alert" inside the menu.
 */
export function CardArchiveMenuItems({
  card,
  archived,
  confirming,
  onConfirmingChange,
  archive,
  restore,
}: Readonly<CardArchiveMenuItemsProps>): React.ReactElement {
  const t = useTranslations("workflow.archive");

  if (archived) {
    return (
      <div>
        <BusyMenuItem
          className={MENU_ITEM_CLASS}
          busy={restore.submitting}
          onClick={() =>
            void restore.post(WORKFLOW_API.CAROUSEL_RESTORE(card.id), {})
          }
        >
          {t("restore")}
        </BusyMenuItem>
        {restore.message && (
          <p
            role="alert"
            className="px-3 pt-1 text-xs"
            style={{ color: NEON_RED }}
          >
            {restore.message}
          </p>
        )}
      </div>
    );
  }
  if (
    card.archiveRefusal &&
    card.archiveRefusal !== ARCHIVE_REFUSAL.PUBLISHED
  ) {
    return (
      <button
        type="button"
        role="menuitem"
        disabled
        className={MENU_ITEM_DISABLED_CLASS}
        style={{ color: TEXT_DIM }}
      >
        {t(REFUSAL_REASON[card.archiveRefusal])}
      </button>
    );
  }
  if (!confirming) {
    return (
      <button
        type="button"
        role="menuitem"
        className={MENU_ITEM_CLASS}
        onClick={() => onConfirmingChange(true)}
      >
        {t("archive")}
      </button>
    );
  }
  return (
    <div className="space-y-1 p-1">
      <p className="px-2 text-xs" style={{ color: TEXT }}>
        {t("confirm")}
      </p>
      <BusyMenuItem
        className={MENU_ITEM_DANGER_CLASS}
        busy={archive.submitting}
        onClick={() =>
          void archive.post(WORKFLOW_API.CAROUSEL_ARCHIVE(card.id), {})
        }
      >
        {t("confirmYes")}
      </BusyMenuItem>
      <button
        type="button"
        role="menuitem"
        className={MENU_ITEM_SECONDARY_CLASS}
        onClick={() => onConfirmingChange(false)}
      >
        {t("cancel")}
      </button>
      {archive.message && (
        <p
          role="alert"
          className="px-2 pt-1 text-xs"
          style={{ color: NEON_RED }}
        >
          {archive.message}
        </p>
      )}
    </div>
  );
}
