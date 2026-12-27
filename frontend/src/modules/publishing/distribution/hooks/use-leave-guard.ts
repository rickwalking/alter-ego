"use client";

import { useEffect, useRef, useState } from "react";
import type { LeaveGuard } from "./types";

/** Links, and the buttons that say they lead away (``data-leaves-page``). */
const LEAVING_SELECTOR = "a[href], button[data-leaves-page]";
const NEW_TAB_TARGET = "_blank";
const PRIMARY_BUTTON = 0;

function isPlainClick(event: MouseEvent): boolean {
  return (
    event.button === PRIMARY_BUTTON &&
    !event.metaKey &&
    !event.ctrlKey &&
    !event.shiftKey &&
    !event.altKey
  );
}

function leavesInThisTab(found: Element | null): found is HTMLElement {
  if (found instanceof HTMLAnchorElement) {
    return (
      found.target !== NEW_TAB_TARGET && found.origin === window.location.origin
    );
  }
  return found instanceof HTMLButtonElement;
}

function guardedTarget(event: MouseEvent): HTMLElement | null {
  if (!isPlainClick(event) || !(event.target instanceof Element)) {
    return null;
  }
  const found = event.target.closest(LEAVING_SELECTOR);
  return leavesInThisTab(found) ? found : null;
}

/**
 * Asks before leaving the page while ``dirty``. A click that leads away in this tab is held
 * and ``asking`` turns on so the page shows its own dialog; ``leave`` replays
 * the click (the router then navigates), ``stay`` drops it. Closing or
 * reloading the tab keeps the browser's own ``beforeunload`` prompt, the only
 * one a page may show there.
 */
export function useLeaveGuard(dirty: boolean): LeaveGuard {
  const [held, setHeld] = useState<HTMLElement | null>(null);
  const replaying = useRef(false);
  const leaving = useRef(false);

  useEffect(() => {
    if (!dirty) {
      return undefined;
    }
    const onBeforeUnload = (event: BeforeUnloadEvent): void => {
      if (leaving.current) {
        return;
      }
      event.preventDefault();
    };
    const onLinkClick = (event: MouseEvent): void => {
      if (replaying.current) {
        replaying.current = false;
        return;
      }
      const link = guardedTarget(event);
      if (!link) {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      setHeld(link);
    };
    const listeners = new AbortController();
    const { signal } = listeners;
    window.addEventListener("beforeunload", onBeforeUnload, { signal });
    document.addEventListener("click", onLinkClick, { capture: true, signal });
    return () => listeners.abort();
  }, [dirty]);

  return {
    asking: held !== null,
    stay: () => setHeld(null),
    leave: () => {
      const link = held;
      setHeld(null);
      if (link) {
        leaving.current = true;
        replaying.current = true;
        link.click();
      }
      return Promise.resolve();
    },
  };
}
