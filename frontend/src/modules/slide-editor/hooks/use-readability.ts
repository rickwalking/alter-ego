import { useQuery } from "@tanstack/react-query";
import { READABILITY_DELAY_MS } from "../look-constants";
import { lookKey, recolors } from "../lib/look";
import { sameContent, slideAt } from "../lib/slides";
import type { EditorView } from "../types";
import type { Readability } from "./types";
import { readabilityKey, readReadability } from "./use-slide-queries";

function rested(signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(resolve, READABILITY_DELAY_MS);
    signal.addEventListener("abort", () => {
      clearTimeout(timer);
      reject(new DOMException("changed again", "AbortError"));
    });
  });
}

const NONE: Readability = { issues: [], checking: false };

/** Texts of the slide that its colours hide, asked once a saved change rests. */
export function useReadability(view: EditorView): Readability {
  const { projectId, slide, language, editing, version, drawing } = view;
  const saved = slideAt(editing.server.slides, slide.index);
  const enabled =
    version === null &&
    drawing?.backgrounds === true &&
    recolors(slide.look) &&
    saved !== undefined &&
    sameContent(saved, slide);
  const place = { slide: slide.index, language };
  const { data, isFetching } = useQuery({
    queryKey: [
      ...readabilityKey(projectId),
      place,
      lookKey(slide.look),
      slide.texts[language],
      slide.sizes[language],
    ],
    queryFn: async ({ signal }) => {
      await rested(signal);
      return readReadability(projectId, place);
    },
    enabled,
    staleTime: Infinity,
    retry: false,
  });
  return enabled ? { issues: data ?? [], checking: isFetching } : NONE;
}
