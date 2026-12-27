"use client";

import type { CopyTextButtonProps } from "./types";

/**
 * The clipboard rejects in insecure contexts; the rejection is swallowed so the
 * caller still succeeds.
 */
async function copyToClipboard(text: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text);
  } catch {}
}

/** Copies ``text``; disabled while the text has unsaved edits. */
export function CopyTextButton({
  text,
  label,
  disabled,
}: Readonly<CopyTextButtonProps>): React.ReactElement {
  return (
    <button
      type="button"
      onClick={() => {
        void copyToClipboard(text);
      }}
      disabled={disabled}
      className="min-h-10 rounded-md border border-[var(--color-border)] px-3 py-1.5 text-sm hover:bg-[var(--color-background)] disabled:cursor-not-allowed disabled:opacity-50"
    >
      {label}
    </button>
  );
}
