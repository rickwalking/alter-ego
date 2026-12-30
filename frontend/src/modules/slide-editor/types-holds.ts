import type { SlideIssue, SlidePictures } from "@/schemas/slide-editor";
import type { EditorPartProps, StartControls } from "./types";

/** What has to change before the pictures can be made. */
export interface Holds {
  /** The first finding of each slide that a check holds, in the order of the slides. */
  findings: SlideIssue[];
  /** The score of the voice holds the texts, and none of them was changed. */
  voice: boolean;
  /** A text or a slide differs from what the checks held. */
  changed: boolean;
}

export interface StartNoticeProps extends EditorPartProps {
  pictures: SlidePictures;
  start: StartControls;
}

export interface StartButtonProps {
  start: StartControls;
  /** The slides are still as they were when the pictures were held. */
  isAnyway: boolean;
}

export interface HeldSlidesProps extends EditorPartProps {
  findings: SlideIssue[];
}

export interface LowVoiceProps extends EditorPartProps {
  pictures: SlidePictures;
}

export interface SlideLinkProps {
  children: React.ReactNode;
  onOpen: () => void;
}

export interface MissingPointsProps extends EditorPartProps {
  /** The list with too few points. */
  list: string;
}
