import { useEffect, useRef, useState, type RefObject } from "react";
import type { Room } from "./types";

/** The size of an element, as it changes. */
export function useRoom(): {
  ref: RefObject<HTMLDivElement | null>;
  room: Room;
} {
  const ref = useRef<HTMLDivElement>(null);
  const [room, setRoom] = useState<Room>({ width: 0, height: 0 });
  useEffect(() => {
    const element = ref.current;
    if (!element) {
      return;
    }
    const observer = new ResizeObserver(([entry]) => {
      if (entry) {
        const { width, height } = entry.contentRect;
        setRoom({ width, height });
      }
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return { ref, room };
}
