"use client";

import { type ReactNode, useEffect, useId, useRef } from "react";
import { createPortal } from "react-dom";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonCard } from "@/components/molecules/neon-card";
import { useIsClient } from "@/lib/use-is-client";
import { useFocusTrap } from "@/lib/use-focus-trap";
import { cn } from "@/lib/utils";

export interface NeonModalProps {
  open: boolean;
  onClose: () => void;
  title?: string;
  children: ReactNode;
  /** Replaces the default Close row; pass `false` for no footer at all. */
  footer?: ReactNode;
  /** `alertdialog` for a dialog that asks to confirm a destructive action. */
  role?: "dialog" | "alertdialog";
  /** Accessible name of the backdrop button (translated by the caller). */
  closeLabel?: string;
  /** Id of the element that describes the dialog (`aria-describedby`). */
  describedBy?: string;
  /** `wide` for a dialog to look through: large, with title and footer in place. */
  size?: "md" | "wide";
}

const CARD_SIZE = {
  md: "max-w-lg overflow-y-auto",
  wide: "flex h-full flex-col overflow-hidden sm:h-[88dvh] lg:max-w-[1100px]",
} as const;

const DEFAULT_CLOSE_LABEL = "Close modal";

/**
 * Modal dialog: Escape or the backdrop closes it; keyboard focus moves into the
 * card on open, Tab / Shift+Tab stay inside it, and focus returns to the
 * element that opened it on close. The card scrolls inside the viewport, so a
 * tall dialog still fits a phone screen. It is drawn at the end of the page, so no
 * button of the page around it lies over it.
 */
export function NeonModal({
  open,
  onClose,
  title,
  children,
  footer,
  role = "dialog",
  closeLabel = DEFAULT_CLOSE_LABEL,
  describedBy,
  size = "md",
}: Readonly<NeonModalProps>): React.ReactElement | null {
  const isClient = useIsClient();
  const cardRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  useFocusTrap(cardRef, open);
  useEffect(() => {
    if (!open) {
      return;
    }
    const handleEscape = (e: KeyboardEvent): void => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    document.addEventListener("keydown", handleEscape);
    return () => document.removeEventListener("keydown", handleEscape);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  const dialog = (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 text-text-primary"
      style={{ background: "rgb(var(--rgb-ground) / 0.85)" }}
      role={role}
      aria-modal="true"
      aria-labelledby={title ? titleId : undefined}
      aria-describedby={describedBy}
    >
      <button
        type="button"
        className="absolute inset-0 cursor-default"
        aria-label={closeLabel}
        onClick={onClose}
      />
      <NeonCard
        ref={cardRef}
        padding="lg"
        className={cn(
          "relative z-10 max-h-[calc(100dvh-2rem)] w-full",
          CARD_SIZE[size],
        )}
      >
        {title && (
          <h2 id={titleId} className="text-lg font-bold mb-4">
            {title}
          </h2>
        )}
        {size === "wide" ? (
          <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
        ) : (
          children
        )}
        {footer ?? (
          <div className="mt-6 flex justify-end gap-2">
            <NeonButton variant="ghost" onClick={onClose}>
              Close
            </NeonButton>
          </div>
        )}
      </NeonCard>
    </div>
  );
  return isClient ? createPortal(dialog, document.body) : dialog;
}
