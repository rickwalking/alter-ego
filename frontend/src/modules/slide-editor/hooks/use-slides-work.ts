import { useMemo, useState } from "react";
import { areComing } from "../lib/pictures";
import { slidesUpdating } from "../lib/slide-work";
import type { DrawnDeck } from "../types";
import type { SlidesWork } from "../types-work";
import type { EditorViewInput } from "./types";
import { useWishedPictures } from "./use-asked-pictures";

type Drawn = Pick<EditorViewInput, "pictures" | "beingDrawn" | "editing">;

/**
 * The slides whose picture is drawn again over the earlier one. Until the API names one,
 * by drawing it or by having no picture for it, that can be any of them.
 */
function useRedrawn(
  { pictures, beingDrawn, editing }: Drawn,
  drawing: DrawnDeck | null,
): readonly number[] {
  const coming = areComing(pictures);
  const [named, setNamed] = useState(false);
  const names =
    beingDrawn.length > 0 || (drawing?.withoutPicture.length ?? 0) > 0;
  const isNamed = coming && (named || names);
  if (named !== isNamed) {
    setNamed(isNamed);
  }
  const { slides } = editing;
  return useMemo(() => {
    if (!coming || drawing === null) {
      return [];
    }
    return isNamed ? beingDrawn : slides.map(({ index }) => index);
  }, [coming, drawing, isNamed, beingDrawn, slides]);
}

/** Which slides are being changed right now, by a run, the export or the designer. */
export function useSlidesWork(
  input: EditorViewInput,
  drawing: DrawnDeck | null,
): SlidesWork {
  const { projectId, editing, work } = input;
  const redrawn = useRedrawn(input, drawing);
  const wished = useWishedPictures(projectId);
  return {
    redrawn: [...redrawn, ...wished],
    updating: slidesUpdating(editing, work),
  };
}
