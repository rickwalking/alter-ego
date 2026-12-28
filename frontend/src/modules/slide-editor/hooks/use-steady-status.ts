import { useEffect, useRef, useState } from "react";
import { SAVE_STATUS, SAVING_SHOWS_MS } from "../constants";
import type { SaveStatus } from "../types";

/**
 * The status as the page shows it: "saving" stays for a moment after a very short save.
 * Only the words wait, never the save, and a save that failed is told at once.
 */
export function useSteadyStatus(status: SaveStatus): SaveStatus {
  const saving = status === SAVE_STATUS.SAVING;
  const [held, setHeld] = useState(saving);
  const since = useRef(0);
  if (saving && !held) {
    setHeld(true);
  }
  useEffect(() => {
    if (saving) {
      since.current = Date.now();
      return;
    }
    if (!held) {
      return;
    }
    const left = SAVING_SHOWS_MS - (Date.now() - since.current);
    const timer = setTimeout(() => setHeld(false), Math.max(0, left));
    return () => clearTimeout(timer);
  }, [saving, held]);
  return held && status === SAVE_STATUS.SAVED ? SAVE_STATUS.SAVING : status;
}
