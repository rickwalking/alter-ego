import type { Move } from "@/schemas/slide-look";
import type { WAYS } from "./move-constants";
import type { EditorPartProps } from "./types";

export type Way = keyof typeof WAYS;

/** The sides of a part on the slide. */
export interface Box {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

/** A move that ends at a line, and where the lines are that it met. */
export interface Snapped {
  move: Move;
  across: number | null;
  down: number | null;
}

/** A part on its way: where it started, and what it can line up with. */
export interface Drag {
  part: string;
  from: Move;
  pointer: Move;
  box: Box;
  slide: Box;
  others: Box[];
  move: Move | null;
}

export interface MoveControlsProps extends EditorPartProps {
  part: string;
}
