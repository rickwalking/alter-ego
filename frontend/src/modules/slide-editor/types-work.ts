import type { SlideEditorState } from "@/schemas/slide-editor";

/** What is being done to a slide that shows its earlier look meanwhile. */
export type SlideWorkKind = "redrawing" | "updating";

/** What is on its way for the whole carousel. */
export interface CarouselWork {
  /** A run writes the slides again. */
  running: boolean;
  /** This page is saving the last changes and having the files made. */
  finishing: boolean;
  files: SlideEditorState["files"];
}

/** The slides that are being changed by someone else than the person, by number. */
export interface SlidesWork {
  redrawn: readonly number[];
  updating: readonly number[];
}

export interface WorkSignProps {
  kind: SlideWorkKind | null;
}

export interface SteadyWordsProps {
  /** Everything that can be said here. */
  all: readonly string[];
  className?: string;
  children: React.ReactNode;
}

export interface EditorSkeletonProps {
  /** Inside the page of the carousel, not on a page of its own. */
  isStep: boolean;
}
