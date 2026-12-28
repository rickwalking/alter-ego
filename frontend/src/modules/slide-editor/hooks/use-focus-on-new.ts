import { useEffect, useRef } from "react";
import type { FocusOnNew } from "./types";

/** Put the caret in the text that opens when a list gets longer. */
export function useFocusOnNew(count: number): FocusOnNew {
  const place = useRef<HTMLDivElement>(null);
  const isNew = useRef(false);
  useEffect(() => {
    if (isNew.current) {
      isNew.current = false;
      place.current?.querySelector("textarea")?.focus();
    }
  }, [count]);
  return {
    place,
    focusNext: () => {
      isNew.current = true;
    },
  };
}
