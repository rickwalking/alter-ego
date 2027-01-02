import type { RefObject } from "react";
import type {
  SlideEditorState,
  SlideIssue,
  SlidePictures,
  SlideSuggestion,
  SlideWork,
} from "@/schemas/slide-editor";
import type { StoredWords } from "../lib/selection";
import type { CarouselWork } from "../types-work";
import type {
  Change,
  EditorView,
  History,
  PlaceSeen,
  SaveStatus,
  SlideEditing,
  TextPlace,
  Wish,
  FilesMade,
} from "../types";

export interface SlideHistory {
  history: History;
  /** The slides right now, also between two renders. */
  now: () => SlideWork[];
  change: (change: Change) => void;
  correct: (slides: SlideWork[]) => void;
  undo: () => number | null;
  redo: () => number | null;
}

export interface SaveLoopInput {
  projectId: string;
  initial: SlideEditorState;
  slides: SlideHistory;
  onBusy: () => void;
}

export interface SavedSlides {
  /** The slides as the API has them. */
  server: SlideEditorState;
  /** The same, also between two renders. */
  known: () => SlideEditorState;
  keep: (state: SlideEditorState) => void;
  status: SaveStatus;
  setStatus: (status: SaveStatus) => void;
  refused: SlideIssue[];
  setRefused: (issues: SlideIssue[]) => void;
  /** The slide that was refused last, also between two renders. */
  heldSlide: () => number | null;
}

export interface Autosave {
  server: SlideEditorState;
  status: SaveStatus;
  /** What held the last approval that was refused. */
  refused: SlideIssue[];
  /** Save now; null when it could not be saved. */
  save: () => Promise<SlideEditorState | null>;
  /** The newest saved slides, read after someone else saved. */
  readNewer: () => Promise<{ base: SlideWork[]; newer: SlideWork[] }>;
  heldSlide: () => number | null;
  forgetRefused: () => void;
  meetConflict: () => void;
}

export interface SlideEditingInput {
  projectId: string;
  initial: SlideEditorState;
  onBusy: () => void;
}

export interface EditorViewInput {
  projectId: string;
  editing: SlideEditing;
  /** Where the person was before the slides opened again. */
  start: PlaceSeen | null;
  readOnly: boolean;
  pictures: SlidePictures | null;
  beingDrawn: readonly number[];
  work: CarouselWork;
}

export interface FinishInput {
  projectId: string;
  editing: SlideEditing;
  running: boolean;
  pictures: SlidePictures | null;
  filesPending: boolean;
  onBusy: () => void;
  /** On the page of the carousel: look at it again instead of going there. */
  onDecided?: () => void;
  onReload: (made: FilesMade | null) => void;
  show: (slide: number) => void;
}

export interface StartInput {
  projectId: string;
  editing: SlideEditing;
  onBusy: () => void;
  onDecided?: () => void;
}

export interface Room {
  width: number;
  height: number;
}

export interface FrameBox {
  left: number;
  top: number;
  width: number;
  height: number;
}

export interface SlideFrame {
  ref: RefObject<HTMLIFrameElement | null>;
  /** Where the slide is in the frame; null until it is drawn. */
  box: FrameBox | null;
  /** A picture of the slide could not be loaded. */
  pictureFailed: boolean;
  onLoad: () => void;
}

/** What the writer is asked, on the slides as they were last saved. */
export interface RewordInput {
  seen: SlideEditorState;
  slide_index: number;
  language: string;
  path: string;
  selection: StoredWords;
  wish: Wish;
  feedback: string;
}

export interface AskInput {
  view: EditorView;
  place: TextPlace;
}

/** A text a suggestion would replace, as it was when it was asked for. */
export interface KnownText {
  place: TextPlace;
  text: string;
}

/** What came of the last request. */
export interface Answer {
  suggestion: SlideSuggestion | null;
  /** The texts it is about, one for each language it changes. */
  about: KnownText[];
  /** Why there is none, as a key of `slideEditor.ask.problems`. */
  problem: string | null;
}

export interface Asking extends Omit<Answer, "about"> {
  asking: boolean;
  ask: (wish: Wish, feedback: string) => Promise<void>;
  use: () => void;
  forget: () => void;
}

/** Texts that the colours of a slide hide, and whether that is being looked at. */
export interface Readability {
  issues: SlideIssue[];
  checking: boolean;
}

/** What to draw: the draft as it is saved, or one of its versions. */
export interface DrawingRequest {
  projectId: string;
  language: string;
  revision: number;
  basedOn: string;
  version: number | null;
  /** Whether pictures are still on the way. */
  coming: boolean;
}

/** Where a list is, and how the next text it gets is opened to be typed. */
export interface FocusOnNew {
  place: RefObject<HTMLDivElement | null>;
  /** The next change of `count` opens a new text, to be typed at once. */
  focusNext: () => void;
}
