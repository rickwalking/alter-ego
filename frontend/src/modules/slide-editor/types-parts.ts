import type { SlideVersion, SlideWork } from "@/schemas/slide-editor";
import type { DrawnDeck, PicturePlace, SaveStatus } from "./types";
import type { SlideWorkKind } from "./types-work";

export interface SaveSignProps {
  /** How the last save went. */
  status: SaveStatus | "draftKept";
}

export interface VersionRowProps {
  version: SlideVersion;
  /** It is being read. */
  opening: boolean;
  /** One of the versions is being read. */
  busy: boolean;
  onSee: () => void;
}

export interface SlideThumbProps {
  slide: SlideWork;
  toFix: number;
  drawing: DrawnDeck | null;
  /** The drawing is on its way. */
  reading: boolean;
  /** Where the picture is, when it is not on the slide. */
  picture: PicturePlace | null;
  /** What is being done to it while its earlier look shows. */
  work: SlideWorkKind | null;
  /** The final files exist: a slide without approval was changed since. */
  finished: boolean;
  position: number;
  current: boolean;
  onShow: () => void;
}
