import type { ReactNode } from "react";
import type {
  CopyEditor,
  CopyField,
  CopyHistory,
  InstagramPublishResult,
  InstagramScheduleControls,
  LinkedInControls,
} from "@/modules/publishing/distribution/hooks/types";
import type { ViewerLanguage } from "@/modules/publishing/distribution/types";
import type { LinkedInStanding } from "@/schemas/linkedin";

/** One slide as the page shows it. */
export interface StageSlide {
  /** Its number in the carousel, counted from 1. */
  number: number;
  url: string;
}

/** The slides: one large, the others as thumbnails. */
export interface SlideStageProps {
  slides: readonly StageSlide[];
  title: string;
  language: ViewerLanguage;
  onLanguage: (language: ViewerLanguage) => void;
  /** The number of the large slide. */
  selected: number;
  onSelect: (number: number) => void;
  /** Slides somebody has to look at. */
  marked: ReadonlySet<number>;
  /** Null while there is no editor for these slides. */
  editorHref: string | null;
  /** Shown under the large slide. */
  children?: ReactNode;
}

export interface SlidePictureProps {
  slide: StageSlide;
  alt: string;
  sizes: string;
  /** Whether it is the first picture to load. */
  first?: boolean;
}

export type StageThumbsProps = Pick<
  SlideStageProps,
  "slides" | "selected" | "onSelect" | "marked"
>;

export type StageBarProps = Pick<
  SlideStageProps,
  "language" | "onLanguage" | "editorHref"
> & {
  position: number;
  total: number;
};

export interface StageStepProps {
  direction: "previous" | "next";
  /** The slide it leads to, if there is one. */
  target: StageSlide | undefined;
  onSelect: (number: number) => void;
}

/** One place the carousel goes to. */
export interface ChannelBlockProps {
  title: string;
  hint?: string;
  children: ReactNode;
}

/** How a channel stands. */
export interface ChannelStatusProps {
  tone: "good" | "bad" | "plain";
  children: ReactNode;
}

export interface ChannelLinkProps {
  href: string;
  /** Whether it leaves the page, in a new tab. */
  external?: boolean;
  children: ReactNode;
}

export interface TextButtonProps {
  onClick: () => void;
  disabled?: boolean;
  children: ReactNode;
}

export interface InstagramBlockProps {
  projectId: string;
  caption: string;
  slideCount: number;
  /** The caption has edits that are not saved. */
  unsaved: boolean;
  onPublished: () => Promise<unknown>;
}

export interface InstagramStatusProps {
  schedule: InstagramScheduleControls;
  /** What the last attempt on this page answered. */
  result: InstagramPublishResult;
}

export interface LinkedInByHandProps {
  text: string;
  language: ViewerLanguage;
  pdfHref: string;
  unsaved: boolean;
}

export interface LinkedInBlockProps extends LinkedInByHandProps {
  projectId: string;
  /** The carousel is approved, so it may be published from here. */
  mayPublish: boolean;
}

export interface LinkedInProfileProps {
  controls: LinkedInControls;
}

export interface LinkedInDirectProps extends LinkedInProfileProps {
  text: string;
  language: ViewerLanguage;
  /** Unsaved, missing or too long text. */
  closed: boolean;
}

export interface LinkedInStatusProps {
  post: LinkedInStanding["post"];
}

export interface LinkedInActionsProps extends LinkedInDirectProps {
  name: string;
}

export interface LinkedInPostProps {
  /** Goes now, or at a time. */
  ask: "ask" | "askLater";
  text: string;
  language: ViewerLanguage;
  name: string;
}

export interface LinkedInPreviewProps extends LinkedInActionsProps {
  onDone: () => void;
}

export interface SiteBlockProps {
  projectId: string;
  isPublic: boolean;
  /** The carousel is approved, so it may go to the site. */
  mayPublish: boolean;
  unsaved: boolean;
  onChanged: () => Promise<unknown>;
}

export interface TakeOffSiteProps {
  onConfirm: () => Promise<void>;
}

export interface BlogActionProps {
  projectId: string;
  isPublic: boolean;
  unsaved: boolean;
}

export interface FilesBlockProps {
  projectId: string;
  title: string;
  /** The slides of the language that is shown. */
  slideUrls: readonly string[];
  pdfHrefs: Readonly<Record<ViewerLanguage, string>>;
  /** The files are the way out, so the PDF is the main action. */
  main: boolean;
  onRebuilt: (artifactVersion: string | null) => void;
  /** Read the carousel again when nothing could be made. */
  onStale: () => void;
  children?: ReactNode;
}

/** One text of the carousel: read first, then edited. */
export interface TextPanelProps {
  editor: CopyEditor;
  field: CopyField;
  history: CopyHistory;
  /** What it is called in "Editar …" and for a screen reader. */
  names: TextPanelNames;
  limits: TextLimits;
  note?: string;
}

export interface TextPanelNames {
  edit: string;
  label: string;
  placeholder: string;
  empty: string;
}

export interface TextLimits {
  characters: number;
  hashtags?: number;
}

export interface TextFactsProps {
  text: string;
  limits: TextLimits;
}

export interface TextRecordProps extends TextFactsProps {
  field: CopyField;
  history: CopyHistory;
  editor: CopyEditor;
}

export interface ReviewTextsProps {
  editor: CopyEditor;
  history: CopyHistory;
  language: ViewerLanguage;
  /** Whether this studio writes for LinkedIn. */
  hasLinkedIn: boolean;
  /** The blog tab, where there is a blog. */
  blog?: ReactNode;
}

export type ReviewTextTab = "caption" | "linkedin" | "blog";

export interface UnsavedTextsGuardProps {
  dirty: boolean;
}

/** What LinkedIn sent back with the person; null when they did not agree. */
export interface LinkedInReturnProps {
  code: string | null;
  state: string | null;
}
