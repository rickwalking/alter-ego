import { useEffect, useRef, type RefObject } from "react";
import { rangeOf } from "../lib/selection";
import type { TextRange } from "../types";

/**
 * Tells what is selected in a field, by mouse, keyboard or touch. `onSelect` misses the
 * handles of a phone, and what is selected stays chosen when the field loses focus.
 */
export function useFieldSelection(
  onRange: (range: TextRange | null) => void,
): RefObject<HTMLTextAreaElement | null> {
  const field = useRef<HTMLTextAreaElement>(null);
  const latest = useRef(onRange);
  useEffect(() => {
    latest.current = onRange;
  }, [onRange]);
  useEffect(() => {
    const read = (): void => {
      if (field.current && document.activeElement === field.current) {
        latest.current(rangeOf(field.current));
      }
    };
    document.addEventListener("selectionchange", read);
    return () => document.removeEventListener("selectionchange", read);
  }, []);
  return field;
}
