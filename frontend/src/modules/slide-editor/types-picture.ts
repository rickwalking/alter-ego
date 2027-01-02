import type { Backdrop } from "@/schemas/slide-look";
import type {
  FoundPhoto,
  FoundPhotos,
  KeptPicture,
  PictureChoice,
  PictureGroup,
  PictureRequest,
  PictureRequests,
} from "@/schemas/slide-picture";
import type {
  PICTURE_PLACES,
  PICTURE_PROBLEMS,
  PICTURE_SOURCES,
  REQUEST_PROBLEMS,
} from "./look-constants";
import type { EditorPartProps } from "./types";

export type PictureSource = (typeof PICTURE_SOURCES)[number];
export type PicturePlaceName = (typeof PICTURE_PLACES)[number];
export type PictureProblem = keyof typeof PICTURE_PROBLEMS;

export interface PicturePickerProps extends EditorPartProps {
  backdrop: Backdrop;
  /** The slide shows a drawing until a photo is chosen. */
  inPlaceOfDrawing?: boolean;
  onChange: (change: Partial<Backdrop>) => void;
}

export interface PictureDialogProps {
  projectId: string;
  /** The picture the slide has now, by the name its look gives it. */
  chosen: string | null;
  /** What to say above the pictures; without it, that they go behind the texts. */
  hint?: string;
  /** Without the photos of others, which need their credit on the slide. */
  ownPicturesOnly?: boolean;
  /** A picture is kept for the carousel: put it on the slide. */
  onKept: (kept: KeptPicture) => void;
}

export interface PictureWindowProps {
  title: string;
  open: boolean;
  /** Without it, large enough to look through many pictures. */
  size?: "md" | "wide";
  onClose: () => void;
  children: React.ReactNode;
}

export interface PictureModalProps extends PictureDialogProps {
  title: string;
  open: boolean;
  onClose: () => void;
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
  /** The name of the place, for pictures that belong to no carousel. */
  place: string;
}

export interface PictureSkeletonProps {
  /** What is being read, for a person who does not see the page. */
  label: string;
}

export interface PictureUploadProps {
  busy: boolean;
  /** Nothing can be sent yet, because the rights are not clear. */
  disabled?: boolean;
  onSend: (file: File) => void;
}

/** A photo of the library a person takes, and what they said about its rights. */
export interface TakenPhoto {
  source: string;
  title: string;
  rightsKnown: boolean;
}

/** A photo from the computer or the phone that the person answers for. */
export interface SentPhoto {
  file: File;
  rightsKnown: boolean;
}

/** What a carousel can be asked to keep. */
export type PictureWanted = PictureChoice | File | SentPhoto | TakenPhoto;

export interface PhotoSearchProps {
  projectId: string;
  busy: boolean;
  onTake: (photo: TakenPhoto) => void;
}

export interface PhotoFormProps {
  onSearch: (name: string) => void;
}

export interface FoundPhotosProps extends PhotoSearchProps {
  name: string;
}

/** What the libraries are asked; `source` is one of them, or all. */
export interface PhotoQuestion {
  projectId: string;
  name: string;
  language: string;
  source: string;
}

export interface SourceFilterProps {
  sources: readonly string[];
  source: string;
  onChoose: (source: string) => void;
}

export interface PhotoSourcesProps {
  /** The answers so far, the newest last. */
  pages: FoundPhotos[];
  onAsk: (source: string) => void;
}

export interface FoundPhotoProps {
  photo: FoundPhoto;
  disabled: boolean;
  onTake: () => void;
}

export interface PhotoGridProps extends Pick<
  PhotoSearchProps,
  "busy" | "onTake"
> {
  pages: FoundPhotos[];
}

export interface RightsNoteProps {
  /** Whether the person has to say that they understood. */
  asks: boolean;
  /** What to say about the rights; without it, what a free licence leaves open. */
  note?: string;
  known: boolean;
  onKnown: (known: boolean) => void;
}

/** Keeps a picture for the carousel, one at a time. */
export interface KeepingPicture {
  busy: boolean;
  problem: PictureProblem | null;
  choose: (choice: PictureChoice) => void;
  send: (file: File | SentPhoto) => void;
  take: (photo: TakenPhoto) => void;
}

/** Where the cover of a new carousel can come from. */
export type CoverPhotoSource = "person" | "library";

export interface CoverPhotoProps {
  source: CoverPhotoSource;
  /** What to say about the rights of whoever is on a photo the person sends. */
  rights: string;
  onKept: (kept: KeptPicture) => void;
}

export interface CoverPhotoModalProps extends CoverPhotoProps {
  title: string;
  open: boolean;
  onClose: () => void;
}

export type RequestProblem =
  | (typeof REQUEST_PROBLEMS)[number]
  | "tooOften"
  | "failed";

/** What a person wants on one slide, and the picture it has now. */
export interface PictureWish {
  slide: number;
  wish: string;
  style: string;
  picture: string | null;
}

/** The pictures asked for on the slides, and how to ask for one. */
export interface AskedPictures {
  asked: PictureRequests | undefined;
  /** The answers could not be read. */
  unread: boolean;
  sending: boolean;
  /** Why the last wish was not taken. */
  refused: RequestProblem | null;
  ask: (wish: PictureWish) => Promise<boolean>;
  readAgain: () => void;
}

export interface AskPictureFormProps {
  name: string;
  /** What to start with: the wish that got a question or failed, and the style. */
  wish: string;
  style: string;
  left: number;
  sending: boolean;
  onAsk: (wish: string, style: string) => void;
  onCancel: () => void;
}

export interface PictureOfferProps {
  request: PictureRequest;
  name: string;
  onUse: (picture: string) => void;
  onAgain: () => void;
}

export interface PictureAnswerProps {
  request: PictureRequest;
  name: string;
}

/** What came of the wish for one slide, and what its form starts with. */
export interface SlideRequest {
  /** The newest request that still has something to say. */
  request: PictureRequest | null;
  underWay: boolean;
  /** Whether a wish can be written now: nothing is being made or offered. */
  takesWish: boolean;
  /** The wish that got a question or failed; empty for a new one. */
  wish: string;
  /** The style chosen last on this slide, or the one of the carousel. */
  style: string;
  /** The person has read it and goes on. */
  settle: () => void;
}

export interface AskingProps extends PicturePickerProps {
  asked: PictureRequests;
  asking: AskedPictures;
}

export interface PictureNewsProps extends PictureOfferProps {
  underWay: boolean;
}
