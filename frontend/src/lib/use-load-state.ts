import { useCallback, useEffect, useState } from "react";

export interface LoadState {
  /** Nothing has arrived yet: the screen shows the shapes of its content. */
  loading: boolean;
  /** The content is on the screen and is being read again. */
  refreshing: boolean;
  begin: () => void;
  /** `loaded` tells whether this read brought content. */
  finish: (loaded: boolean) => void;
}

/**
 * The two waiting states of a list that is read by hand. It starts as a first
 * load, so the first paint never shows an empty list. After the first answer
 * with content, later reads are refreshes.
 */
export function useLoadState(): LoadState {
  const [reading, setReading] = useState(true);
  const [hasContent, setHasContent] = useState(false);
  const begin = useCallback((): void => setReading(true), []);
  const finish = useCallback((loaded: boolean): void => {
    setReading(false);
    if (loaded) setHasContent(true);
  }, []);
  return {
    loading: reading && !hasContent,
    refreshing: reading && hasContent,
    begin,
    finish,
  };
}

/**
 * Read on mount and whenever the (stable) reader changes; null reads nothing.
 * `stop` ends a read that is no longer wanted.
 */
export function useLoadOnChange(
  load: (() => Promise<unknown>) | null,
  stop?: () => void,
): void {
  useEffect(() => {
    if (load) void load();
    return stop;
  }, [load, stop]);
}
