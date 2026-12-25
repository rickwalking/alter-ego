import { useState } from "react";
import type { SavedCoverHiding, SavedCoverHidingDeps } from "./types";
import { savedCoverSelector } from "./use-saved-cover-focus";

const UNDO_SELECTOR = "[data-saved-cover-undo]";

function hideSelector(id: string): string {
  return `[data-saved-cover-hide="${id}"]`;
}

/**
 * Hide a cover and take the last hide back. The pressed button goes away or is
 * disabled meanwhile, so the focus moves to "Undo", to the cover that came back,
 * or, after a failure, to the pressed button again.
 */
export function useSavedCoverHiding({
  change,
  focusAfter,
  onHidden,
}: SavedCoverHidingDeps): SavedCoverHiding {
  const [hiddenId, setHiddenId] = useState<string | null>(null);
  const hide = (assetId: string): void =>
    change.mutate(
      { assetId, hidden: true },
      {
        onError: () => focusAfter(hideSelector(assetId)),
        onSuccess: () => {
          focusAfter(UNDO_SELECTOR);
          setHiddenId(assetId);
          onHidden?.(assetId);
        },
      },
    );
  const undo = (): void => {
    if (hiddenId === null) {
      return;
    }
    change.mutate(
      { assetId: hiddenId, hidden: false },
      {
        onError: () => focusAfter(UNDO_SELECTOR),
        onSuccess: () => {
          focusAfter(savedCoverSelector(hiddenId));
          setHiddenId(null);
        },
      },
    );
  };
  return {
    hide,
    undo,
    hiddenId,
    pending: change.isPending,
    failed: change.isError,
  };
}
