import {
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type RefObject,
} from "react";
import type { SavedCoverFocus, SavedCoverStops } from "./types";

const STEP_BY_KEY: Readonly<Record<string, number>> = {
  ArrowRight: 1,
  ArrowDown: 1,
  ArrowLeft: -1,
  ArrowUp: -1,
};

/** Whether the owner's focus is still in ``area``, or lost with what held it. */
function mayTakeFocus(area: HTMLElement): boolean {
  const active = document.activeElement;
  return active === null || active === document.body || area.contains(active);
}

/** Focuses ``selector`` in ``area`` once nothing is running and it is there. */
function useFocusOnceSettled(
  areaRef: RefObject<HTMLElement | null>,
  settling: boolean,
): (selector: string | null) => void {
  const wanted = useRef<string | null>(null);
  useEffect(() => {
    const area = areaRef.current;
    if (settling || area === null || wanted.current === null) return;
    const element = area.querySelector<HTMLElement>(wanted.current);
    if (element === null) return;
    wanted.current = null;
    if (mayTakeFocus(area)) element.focus();
  });
  return (selector) => {
    wanted.current = selector;
  };
}

/** The button that chooses a saved cover. */
export function savedCoverSelector(id: string): string {
  return `[data-saved-cover="${id}"]`;
}

/**
 * The keyboard's place among the saved covers of ``areaRef``. One cover is the
 * Tab stop: the last one focused, else the chosen one, else the first. The arrow
 * keys move the focus and choose nothing, because a choice on the publish step
 * renders slide 1 again at once. ``focusAfter`` moves the focus when a change has
 * settled, unless the owner went to another field meanwhile.
 */
export function useSavedCoverFocus(
  areaRef: RefObject<HTMLElement | null>,
  { ids, selectedId, settling }: SavedCoverStops,
): SavedCoverFocus {
  const focusAfter = useFocusOnceSettled(areaRef, settling);
  const [lastId, setLastId] = useState<string | null>(null);
  const tabStopId =
    [lastId, selectedId].find((id) => id !== null && ids.includes(id)) ??
    ids[0];

  const onKeyDown = (event: KeyboardEvent<HTMLElement>): void => {
    const step = STEP_BY_KEY[event.key];
    const onCover = event.target as HTMLElement;
    const index = ids.indexOf(onCover.dataset.savedCover ?? "");
    if (step === undefined || index === -1) return;
    event.preventDefault();
    const nextId = ids[(index + step + ids.length) % ids.length] ?? "";
    areaRef.current
      ?.querySelector<HTMLElement>(savedCoverSelector(nextId))
      ?.focus();
  };
  return {
    tabStopId,
    onVisit: setLastId,
    onKeyDown,
    focusAfter,
  };
}
