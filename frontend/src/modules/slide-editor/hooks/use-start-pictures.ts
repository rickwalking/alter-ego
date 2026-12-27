import { useCallback, useState } from "react";
import {
  PICTURE_REFUSALS,
  PICTURES_FAILED,
  PICTURES_STARTED,
} from "../constants";
import { isBusy, isDraftChanged, refusalCode } from "../lib/refusal";
import type { StartControls } from "../types";
import { startPictures } from "./use-slide-queries";
import type { StartInput } from "./types";

/** Why it was refused; null when the pictures are on their way all the same. */
function reasonOf(error: unknown): string | null {
  const code = refusalCode(error);
  if (isBusy(error) || code === PICTURES_STARTED) {
    return null;
  }
  return code !== null && PICTURE_REFUSALS.has(code) ? code : PICTURES_FAILED;
}

/** Save what is left and have the pictures made from the slides as they are. */
export function useStartPictures({
  projectId,
  editing,
  onBusy,
  onDecided,
}: StartInput): StartControls {
  const { save, loadNewer } = editing;
  const [starting, setStarting] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);

  const start = useCallback(async (): Promise<void> => {
    setStarting(true);
    setRefused(null);
    try {
      const saved = await save();
      if (saved) {
        await startPictures(projectId, saved);
      }
    } catch (error) {
      if (isDraftChanged(error)) {
        await loadNewer(false);
      }
      setRefused(reasonOf(error));
    } finally {
      setStarting(false);
      onBusy();
      onDecided?.();
    }
  }, [save, loadNewer, projectId, onBusy, onDecided]);

  return { starting, refused, start: () => void start() };
}
