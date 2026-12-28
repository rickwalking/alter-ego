import { useState } from "react";

export interface PressedButton {
  /** The key of the button whose work runs now; null while nothing runs. */
  pressed: string | null;
  press: (key: string) => void;
}

/**
 * Which button of a group started the work that `busy` reports. The memory
 * ends with the work, so later work from elsewhere marks no button.
 */
export function usePressed(busy: boolean): PressedButton {
  const [key, setKey] = useState<string | null>(null);
  const [wasBusy, setWasBusy] = useState(busy);
  if (wasBusy !== busy) {
    setWasBusy(busy);
    if (!busy) {
      setKey(null);
    }
  }
  return { pressed: busy ? key : null, press: setKey };
}
