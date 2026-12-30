import { useCallback, useEffect, useRef } from "react";

/** How far the approval of this page is. */
export interface ApprovalProgress {
  /** Somebody works on the approved carousel. */
  working: boolean;
  /** The approval was refused, or the run after it broke. */
  failed: boolean;
  /** The publishing part is on the page. */
  publishable: boolean;
}

interface LandAfterApproval {
  /** The reviewer's column. */
  column: React.RefObject<HTMLDivElement | null>;
  /** The publishing part, which takes the place of the decision. */
  publishing: React.RefObject<HTMLElement | null>;
  /** To be called when the person approves. */
  onApproved: () => void;
}

/** ``followed``: the page was already seen working on the approval. */
type Awaited = "none" | "pressed" | "followed";

/** The pressed button is gone, so without another choice the page itself has the focus. */
function wentOn(column: HTMLElement | null): boolean {
  const focused = document.activeElement;
  return focused !== document.body && !column?.contains(focused);
}

function landOn(target: HTMLElement | null, column: HTMLElement | null): void {
  if (wentOn(column)) {
    return;
  }
  target?.focus({ preventScroll: true });
  target?.scrollIntoView({ block: "start" });
}

/**
 * Takes the person who approved to who works on it, then to the publish buttons, which
 * stand higher on the page than the button that was pressed. Only this visit counts:
 * nobody is moved who opens an approved carousel, comes back from another tab, or went
 * on to something else on the page.
 */
export function useLandAfterApproval({
  working,
  failed,
  publishable,
}: ApprovalProgress): LandAfterApproval {
  const column = useRef<HTMLDivElement>(null);
  const publishing = useRef<HTMLElement>(null);
  const awaited = useRef<Awaited>("none");
  useEffect(() => {
    if (awaited.current === "none") {
      return;
    }
    if (failed || publishable) {
      awaited.current = "none";
      landOn(failed ? column.current : publishing.current, column.current);
      return;
    }
    if (working && awaited.current === "pressed") {
      awaited.current = "followed";
      landOn(column.current, column.current);
    }
  }, [working, failed, publishable]);
  const onApproved = useCallback(() => {
    awaited.current = "pressed";
  }, []);
  return { column, publishing, onApproved };
}
