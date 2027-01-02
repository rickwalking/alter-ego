import type { RefObject } from "react";
import type {
  FinishSlides,
  SlideFont,
  SlideEditorState,
  SlideIssue,
  SlidePictures,
  SlideSuggestion,
  SlideVersionSlides,
  SlideWork,
} from "@/schemas/slide-editor";
import type { Move, SlideLook } from "@/schemas/slide-look";
import type { SAVE_STATUS, WISHES } from "./constants";
import type { SlidesWork } from "./types-work";

export type SaveStatus = (typeof SAVE_STATUS)[keyof typeof SAVE_STATUS];

/** Where the picture of one slide is, when it is not on the slide. */
export type PicturePlace = "drawing" | "queued" | "missing" | "later";

/** What is asked of the writer. */
export type Wish = (typeof WISHES)[keyof typeof WISHES];

export type LookChange = (look: SlideLook) => SlideLook;

/** One change of a slide's look; `control` joins the moves of one slider in one step. */
export interface Restyle {
  slide: number;
  change: LookChange;
  control?: string;
}

/** One text of one slide in one language. */
export interface TextPlace {
  slide: number;
  language: string;
  path: string;
}

/** A point of a list: where it was, or null for a new one, and its icon. */
export interface Point {
  from: number | null;
  icon: string;
}

/** Other points for one list of a slide. */
export interface Rearranged {
  slide: number;
  list: string;
  points: Point[];
  /** Where the last of the points goes, for one that has no place of its own. */
  move?: Move;
}

/** A stretch of a text as it is typed, by its characters. */
export interface TextRange {
  start: number;
  end: number;
}

/** Whole words a person selected in a text, and the text they are in. */
export interface TextPart extends TextPlace, TextRange {
  text: string;
}

/** The slides before a change, and the slide it was made on. */
export interface HistoryStep {
  slides: SlideWork[];
  slide: number;
}

/** What is on the page, and the steps around it. */
export interface History {
  slides: SlideWork[];
  past: HistoryStep[];
  future: HistoryStep[];
  /** The text being typed, so that a word is one step and not one per letter. */
  typing: { key: string; at: number } | null;
}

export interface Change {
  slides: SlideWork[];
  slide: number;
  typing?: { key: string; at: number };
}

/** A drawing taken apart: its head once, and a body for each slide. */
export interface DrawnDeck {
  shell: string;
  bodies: string[];
  /** The stylesheets of the fonts a person chose. */
  fonts: string[];
  selector: string;
  width: number;
  height: number;
  /** The slides whose picture is not made. */
  withoutPicture: number[];
  /** The slides with nothing under the picture somebody chose. */
  withoutOwnPicture: number[];
  /** Whether a slide can get another background, shade, label and letter weight. */
  backgrounds: boolean;
  /** The colours of the template. */
  palette: string[];
}

/** What a person does in the drawing. */
export interface DrawingActions {
  select: (path: string | null) => void;
  /** The words selected in a text; null when only a caret is left. */
  choose: (path: string, range: TextRange | null) => void;
  type: (path: string, text: string) => void;
  undo: () => void;
  redo: () => void;
  /** Put a part of the slide somewhere else. */
  move: (part: string, move: Move) => void;
}

/** What the drawing shows of the work: its texts and whether they can change. */
export interface DrawingContent {
  texts: Record<string, string>;
  names: (path: string) => string;
  selected: string | null;
  look: SlideLook;
  language: string;
  /** Every family there is to choose. */
  fonts: SlideFont[];
  locked: boolean;
  /** No part can be moved. */
  fixed: boolean;
  /** What the handle does, said aloud. */
  moveName: string;
}

/** The slide shown large, with how to edit it. */
export interface LiveDrawing extends DrawingContent, DrawingActions {
  onMeasured: (pixels: number | null) => void;
}

/** The slides on the page and everything that can be done with them. */
export interface SlideEditing {
  server: SlideEditorState;
  slides: SlideWork[];
  status: SaveStatus;
  refused: SlideIssue[];
  canUndo: boolean;
  canRedo: boolean;
  type: (place: TextPlace, text: string) => void;
  /** Put a text in place of another, and `other` in its language, as one step to undo. */
  replace: (
    place: TextPlace,
    text: string,
    other?: SlideSuggestion["other"],
  ) => void;
  resize: (place: TextPlace, step: number) => void;
  /** Other points for a list, or the same ones in another order or with other icons. */
  arrange: (points: Rearranged) => void;
  restyle: (restyle: Restyle) => void;
  /** Put the background and shade of a slide on every slide. */
  /** One family for every text of every slide; without one, the template's own. */
  fontOnAll: (slide: number, font: SlideFont | undefined) => void;
  restyleAll: (slide: SlideWork, hasBackgrounds: boolean) => void;
  approve: (slide: number) => void;
  /** Take back the approval of a slide, so that it can be changed. */
  reopen: (slide: number) => void;
  /** Approve every slide, to be saved next. */
  approveAll: () => void;
  /** The slide the checks held at the last save, if any. */
  heldSlide: () => number | null;
  putBack: (slides: SlideWork[]) => void;
  /** Take back what was changed in texts that are published. */
  putPublishedBack: () => void;
  undo: () => number | null;
  redo: () => number | null;
  save: () => Promise<SlideEditorState | null>;
  loadNewer: (keepMine: boolean) => Promise<void>;
  /** Someone else saved first: the page has to ask what to keep. */
  meetConflict: () => void;
  /** A run is on: the page has to look at it. */
  meetBusy: () => void;
}

/** The editor as a step of the page that makes the carousel. */
export interface SlidesStep {
  /** Who works on the carousel now, above the slide. */
  status: React.ReactNode;
  /** The slides whose picture is being drawn right now. */
  drawing: readonly number[];
  /** Where the carousel stands; when it changes, the slides are read again. */
  turn: string;
  /** Something was decided or got further: the page has to look at the carousel again. */
  onDecided: () => void;
}

export interface SlideEditorPageProps {
  projectId: string;
  /** Left out when the editor has a page of its own. */
  step?: SlidesStep;
  /** The class of a font the drawings use and the page has to load. */
  fontClassName: string;
}

export interface OpenEditorLinkProps {
  projectId: string;
  /** Whether the slides are written; nothing is offered before. */
  ready: boolean;
}

export interface WaitingEditsProps {
  projectId: string;
  /** The step that waits; the slides are asked for again at each one. */
  step: string;
}

/** New files, and whether the carousel has to be approved again. */
export type FilesMade = Exclude<FinishSlides["outcome"], "review_continues">;

/** How often the editor opened, and what the last finish did. */
export interface OpenedEditor {
  times: number;
  made: FilesMade | null;
  /** Where the person was before the slides opened again. */
  place: PlaceSeen | null;
}

/** The slide and language a person looks at. */
export interface PlaceSeen {
  slide: number;
  language: string;
}

export interface SlideEditorProps {
  projectId: string;
  initial: SlideEditorState;
  /** Whether a run is changing the carousel right now. */
  running: boolean;
  /** Where the pictures are; null once the final files exist. */
  pictures: SlidePictures | null;
  step?: SlidesStep;
  /** Whether saved slides still wait to be made into files. */
  filesPending: boolean;
  files: SlideEditorState["files"];
  /** What finishing did just before this editor opened again. */
  made: FilesMade | null;
  /** Where to open; a place that is gone counts as none. */
  place: PlaceSeen | null;
  onPlace: (place: PlaceSeen) => void;
  /** Ask whether a run is on. */
  onBusy: () => void;
  /** Open the slides again as they are saved. */
  onReload: (made: FilesMade | null) => void;
}

/** What the parts of the editor share. */
export interface EditorView {
  projectId: string;
  editing: SlideEditing;
  /** The slides on the page: the work, or the version that is seen. */
  slides: SlideWork[];
  slide: SlideWork;
  current: number;
  language: string;
  selected: string | null;
  /** The words selected in the open text, while the text is as it was then. */
  part: TextPart | null;
  version: SlideVersionSlides | null;
  /** No slide takes a change: a run is on or a version is seen. */
  readOnly: boolean;
  /** The texts of this language take no change; the look still may. */
  textsLocked: boolean;
  pictures: SlidePictures | null;
  /** The slides whose picture is being drawn right now. */
  beingDrawn: readonly number[];
  /** The slides that are changed over their earlier look right now. */
  work: SlidesWork;
  drawing: DrawnDeck | null;
  drawingFailed: boolean;
  retryDrawing: () => void;
  show: (slide: number) => void;
  setLanguage: (language: string) => void;
  select: (path: string | null) => void;
  choose: (path: string, range: TextRange | null) => void;
  seeVersion: (version: SlideVersionSlides | null) => void;
  undo: () => void;
  redo: () => void;
}

export interface EditorPartProps {
  view: EditorView;
}

export interface FinishControls {
  finishing: boolean;
  /** Whether it can be finished now. */
  ready: boolean;
  /** A finished carousel that nobody changed since its files were made. */
  unchanged: boolean;
  /** The final files exist: finishing saves the changes and makes them again. */
  finished: boolean;
  /** Why the last try was refused, as a message key. */
  refused: string | null;
  finish: () => void;
}

export interface EditorTopBarProps extends EditorPartProps {
  projectId: string;
  /** The page around it has its own way back. */
  isStep: boolean;
  finish: FinishControls;
}

export interface BackLinkProps {
  projectId: string;
  unsaved: boolean;
}

export interface VersionsMenuProps {
  projectId: string;
  onVersion: (version: SlideVersionSlides) => void;
}

export interface SlideFrameProps {
  drawing: DrawnDeck;
  position: number;
  /** The room the slide may take. */
  room: { width: number; height: number };
  title: string;
  live?: LiveDrawing;
  /** Shown over the slide. */
  children?: React.ReactNode;
}

export interface SlideStageProps extends EditorPartProps {
  /** Who works on the carousel now. */
  status: React.ReactNode;
  onMeasured: (pixels: number | null) => void;
}

export interface TextPanelProps extends EditorPartProps {
  path: string;
  pixels: number | null;
}

export interface TextInPlaceProps extends EditorPartProps {
  place: TextPlace;
}

export interface AskNewsProps {
  /** Who is asked. */
  name: string;
  asking: boolean;
  /** A key of `slideEditor.ask.problems`. */
  problem: string | null;
}

export interface AskReopenProps {
  /** Who would be asked. */
  name: string;
  onReopen: () => void;
}

export interface AskFormProps {
  name: string;
  part: TextPart | null;
  asking: boolean;
  feedback: string;
  feedbackRef: RefObject<HTMLTextAreaElement | null>;
  onFeedback: (feedback: string) => void;
  onAsk: (wish: Wish) => void;
  onWholeText: () => void;
}

export interface SuggestedWordsProps {
  words: Pick<SlideSuggestion, "before" | "after">;
  language: string;
  /** Whether the language is said, because there are two. */
  named: boolean;
}

export interface SuggestionProps {
  suggestion: SlideSuggestion;
  language: string;
  /** The language that has the same text and can take the change; null without one. */
  otherLanguage: string | null;
  onUse: () => void;
  onKeep: () => void;
  onAgain: () => void;
}

export interface InlineTextProps {
  text: string;
}

export interface SidePanelProps extends EditorPartProps {
  pixels: number | null;
}

export interface TextRowProps extends TextPanelProps {
  name: string;
  /** False for a text the carousel keeps and this slide does not show. */
  shown: boolean;
}

export interface IssueRowProps extends EditorPartProps {
  issue: SlideIssue;
  /** Go to the text it is about; null when that is not known. */
  onOpen: (() => void) | null;
}

export interface SizeControlProps {
  step: number;
  pixels: number | null;
  disabled: boolean;
  onStep: (step: number) => void;
}

export interface LengthMeterProps {
  length: number;
  max: number;
}

export interface NoticeProps {
  children: React.ReactNode;
  /** Said at once by a screen reader. */
  urgent?: boolean;
}

export interface EditorUnavailableProps {
  projectId: string;
  notReady: boolean;
  onRetry: () => void;
}

export interface FilesNoticeProps {
  made: FilesMade;
  projectId: string;
}

export type PictureNoticeProps = Pick<
  EditorNoticesProps,
  "view" | "running" | "projectId" | "isStep"
>;

/** Asking for the pictures, and why the last try was refused. */
export interface StartControls {
  starting: boolean;
  refused: string | null;
  start: () => void;
}

export type StateNoticesProps = Pick<EditorNoticesProps, "view" | "running">;

export interface EditorNoticesProps extends EditorPartProps {
  projectId: string;
  running: boolean;
  files: SlideEditorState["files"];
  made: FilesMade | null;
  finish: FinishControls;
  start: StartControls;
  isStep: boolean;
}

export type FinishNoticesProps = Pick<
  EditorNoticesProps,
  "view" | "finish" | "files"
>;

export interface DrawingQuery {
  drawing: DrawnDeck | null;
  failed: boolean;
  retry: () => void;
}
