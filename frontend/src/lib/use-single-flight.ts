import { useCallback, useRef, useState } from "react";

export interface SingleFlight {
  /** The key of the work that runs now; null while nothing runs. */
  pending: string | null;
  /** Run the work, unless other work of this group is still running. */
  run: (key: string, work: () => Promise<unknown>) => Promise<void>;
}

/**
 * One piece of work at a time for a group of buttons. The key says which
 * button was pressed. The lock is a ref, so a second press before the next
 * paint is refused too, and it opens again when the work fails.
 */
export function useSingleFlight(): SingleFlight {
  const running = useRef(false);
  const [pending, setPending] = useState<string | null>(null);
  const run = useCallback(
    async (key: string, work: () => Promise<unknown>): Promise<void> => {
      if (running.current) return;
      running.current = true;
      setPending(key);
      try {
        await work();
      } finally {
        running.current = false;
        setPending(null);
      }
    },
    [],
  );
  return { pending, run };
}
