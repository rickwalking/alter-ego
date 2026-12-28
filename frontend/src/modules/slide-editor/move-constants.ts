/** The parts of a slide that are no text of their own, as the API names them. */
export const LOOSE_PARTS = { LABEL: "label", DRAWING: "drawing" } as const;

/** How far a part can go, in pixels of the file. */
export const FARTHEST = { x: 1080, y: 1350 } as const;

/** One press of an arrow, and one with Shift. */
export const MOVE_STEP = { small: 10, large: 50 } as const;

/** The way of each arrow key, also as keys of `slideEditor.move.ways`. */
export const WAYS = {
  ArrowLeft: { x: -1, y: 0 },
  ArrowUp: { x: 0, y: -1 },
  ArrowDown: { x: 0, y: 1 },
  ArrowRight: { x: 1, y: 0 },
} as const;

/** How near a line a dragged part has to be to snap to it. */
export const SNAP_DISTANCE = 12;

/** A shorter drag is a click. */
export const DRAG_START = 3;

/** The space between a part and its handle. */
export const HANDLE_GAP = 8;

/** Where an added text starts, from the left and the top of the slide. */
export const ADDED_EDGE = 90;
