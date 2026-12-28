"use client";

import { useIsMutating, type Mutation } from "@tanstack/react-query";
import { CAROUSEL_WORK } from "@/modules/carousel-presentation";
import type { ForOneCarousel, SlidesMadeAgain } from "./types";

/** Whether a request of this kind is on its way for the carousel. */
function isFor(
  { state, options }: Mutation,
  work: string,
  projectId: string,
): boolean {
  const asked = state.variables as ForOneCarousel | undefined;
  return options.mutationKey?.[0] === work && asked?.projectId === projectId;
}

/** Which slides this page is having made again, whichever button asked for it. */
export function useSlidesMadeAgain(projectId: string): SlidesMadeAgain {
  const all = useIsMutating({
    predicate: (each) => isFor(each, CAROUSEL_WORK.ALL_SLIDES, projectId),
  });
  const cover = useIsMutating({
    predicate: (each) => isFor(each, CAROUSEL_WORK.COVER, projectId),
  });
  return { all: all > 0, cover: cover > 0 };
}
