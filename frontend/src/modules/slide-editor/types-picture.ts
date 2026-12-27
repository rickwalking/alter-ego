import type { Backdrop } from "@/schemas/slide-look";
import type { PictureChoice, PictureGroup } from "@/schemas/slide-picture";
import type { PICTURE_PROBLEMS, PICTURE_SOURCES } from "./look-constants";
import type { EditorPartProps } from "./types";

export type PictureSource = (typeof PICTURE_SOURCES)[number];
export type PictureProblem = keyof typeof PICTURE_PROBLEMS;

export interface PicturePickerProps extends EditorPartProps {
  backdrop: Backdrop;
  onChange: (change: Partial<Backdrop>) => void;
}

export interface PictureDialogProps {
  projectId: string;
  /** The picture the slide has now, by the name its look gives it. */
  chosen: string | null;
  /** A picture is kept for the carousel: put it on the slide. */
  onKept: (picture: string) => void;
}

export interface PictureListProps extends Pick<
  PictureDialogProps,
  "projectId" | "chosen"
> {
  source: PictureSource;
  busy: boolean;
  onChoose: (choice: PictureChoice) => void;
}

export interface PictureGroupProps extends Pick<
  PictureListProps,
  "chosen" | "busy" | "onChoose"
> {
  group: PictureGroup;
}

export interface PictureUploadProps {
  busy: boolean;
  onSend: (file: File) => void;
}

/** Keeps a picture for the carousel, one at a time. */
export interface KeepingPicture {
  busy: boolean;
  problem: PictureProblem | null;
  choose: (choice: PictureChoice) => void;
  send: (file: File) => void;
}
