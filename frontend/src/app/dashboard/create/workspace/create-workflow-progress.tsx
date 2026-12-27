"use client";

import type { EditorialWorkflowState } from "@/modules/publishing";
import { livePictures } from "./live-pictures";
import { SlideProgressGrid } from "./slide-progress-grid";

interface CreateWorkflowProgressProps {
  state: EditorialWorkflowState | null;
}

/**
 * Each slide's picture while the pictures are drawn, under the box that says who works.
 *
 * Every other step is told by that box alone.
 */
export function CreateWorkflowProgress({
  state,
}: Readonly<CreateWorkflowProgressProps>): React.JSX.Element | null {
  const slides = livePictures(state);
  return slides.length > 0 ? <SlideProgressGrid slides={slides} /> : null;
}
