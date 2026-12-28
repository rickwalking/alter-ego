import type { Move } from "@/schemas/slide-look";
import { SNAP_DISTANCE } from "../move-constants";
import type { Box, Snapped } from "../types-move";

interface Line {
  /** How much further the part goes to lie on the line. */
  by: number;
  at: number | null;
}

const middle = (start: number, end: number): number => (start + end) / 2;

/** The nearest line for one direction; `own` are the places that can lie on one. */
function nearest(own: number[], lines: number[]): Line {
  let best: Line = { by: 0, at: null };
  let distance = SNAP_DISTANCE;
  for (const at of lines) {
    for (const place of own) {
      const by = at - place;
      if (Math.abs(by) < distance) {
        distance = Math.abs(by);
        best = { by, at };
      }
    }
  }
  return best;
}

/**
 * A move of a part that was at `box`, a little further when that puts it in the middle
 * of the slide or in line with another part.
 */
export function snapped(
  move: Move,
  box: Box,
  { slide, others }: { slide: Box; others: Box[] },
): Snapped {
  const { left, right, top, bottom } = box;
  const across = nearest(
    [left, middle(left, right), right].map((place) => place + move.x),
    [
      middle(slide.left, slide.right),
      ...others.flatMap((other) => [other.left, other.right]),
    ],
  );
  const down = nearest(
    [top, middle(top, bottom), bottom].map((place) => place + move.y),
    [
      middle(slide.top, slide.bottom),
      ...others.flatMap((other) => [other.top, other.bottom]),
    ],
  );
  return {
    move: { x: move.x + across.by, y: move.y + down.by },
    across: across.at,
    down: down.at,
  };
}
