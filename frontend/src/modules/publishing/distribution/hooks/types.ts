import type { LinkedInProblem } from "@/modules/publishing/distribution/lib/linkedin-problem";
import type { ViewerLanguage } from "@/modules/publishing/distribution/types";
import type { LinkedInStanding } from "@/schemas/linkedin";
import type {
  POST_STATE,
  UPLOAD_FAILURE,
} from "@/modules/publishing/distribution/constants";
import type { Dispatch, KeyboardEvent, SetStateAction } from "react";
import type { UseMutationResult } from "@tanstack/react-query";
import type { ChatStream } from "@/lib/use-chat-stream";
/**
 * Distribution hook return/payload types (colocated `types.ts`).
 *
 * Per the component-type-location convention
 * (`frontend/scripts/component-type-location.config.mjs`), hook object shapes
 * live here rather than inline in the `use-*.ts` files.
 */

import type { Message } from "@/schemas/chat";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import type { CoverGenerations as CoverGenerationsView } from "./cover-generation-schema";

export interface UsePublishChatReturn {
  conversationId: string | null;
  messages: Message[];
  isStreaming: boolean;
  sendMessage: (content: string) => void;
}

export interface InstagramPublishPayload {
  projectId: string;
  caption: string;
}

/** One editable text of the publish page. */
export type CopyField = "caption" | "linkedinPt" | "linkedinEn";

/** Where the editor reads the saved texts from (a project, or its merge). */
export type CopySource = Pick<
  CarouselProjectResponse,
  "caption" | "linkedin_post_pt" | "linkedin_post_en"
>;

/** The three editable texts, as the editor holds them. */
export type CopyTextsState = Readonly<Record<CopyField, string>>;

/** The caption / LinkedIn texts one save sends (snake_case API fields). */
export interface CarouselCopyTexts {
  caption?: string;
  linkedin_post_pt?: string;
  linkedin_post_en?: string;
}

/** One caption / LinkedIn save at the loaded lock version. */
export interface CarouselCopySaveInput {
  projectId: string;
  lockVersion: number;
  texts: CarouselCopyTexts;
}

/** Saves the given texts; rejects with the API error when refused. */
export type SaveCopy = (texts: CarouselCopyTexts) => Promise<void>;

/** Where the caption / LinkedIn save stands. */
export type CopySaveStatus =
  | { kind: "idle" }
  | { kind: "saving" }
  | { kind: "saved" }
  | { kind: "error"; errorKey: string };

/** The publish-page editor of the caption and the LinkedIn posts. */
export interface CopyEditorState {
  /** The project's texts as last rendered (a change means a refetch). */
  seen: CopyTextsState;
  saved: CopyTextsState;
  draft: CopyTextsState;
  status: CopySaveStatus;
}

/** One save of the copy editor: its state, setter, save call and fields. */
export interface SaveDirtyFieldsInput {
  state: CopyEditorState;
  setState: Dispatch<SetStateAction<CopyEditorState>>;
  onSaveCopy: SaveCopy | undefined;
  fields: readonly CopyField[];
}

/** What ``useCopyEditor`` hands the publish panel. */
export interface CopyEditor {
  draft: CopyTextsState;
  /** The texts as last saved (what the history compares against). */
  saved: CopyTextsState;
  status: CopySaveStatus;
  /** False when the page wired no save (read-only preview). */
  canSave: boolean;
  isDirty: (fields: readonly CopyField[]) => boolean;
  setText: (field: CopyField, text: string) => void;
  save: (fields: readonly CopyField[]) => Promise<void>;
}

/** How the Instagram post stands, and where it is once it is out. */
export interface InstagramPost {
  state: (typeof POST_STATE)[keyof typeof POST_STATE];
  permalink: string | null;
}

/** Publishing on Instagram now. */
export interface InstagramPublishControls {
  result: InstagramPublishResult;
  isPublishing: boolean;
  publish: (caption: string) => Promise<void>;
}

/** What the last attempt on this page answered. */
export interface InstagramPublishResult {
  status: "idle" | "success" | "error";
  message?: string;
}

/** The carousel on the public site. */
export interface SitePublication {
  /** Its page there. */
  href: string;
  pending: boolean;
  /** The last try to publish it failed. */
  failed: boolean;
  publish: () => Promise<void>;
  /** Rejects when it is refused. */
  takeOff: () => Promise<void>;
}

/** Making the files of a carousel again. */
export interface RefreshFiles {
  refresh: () => Promise<void>;
  pending: boolean;
  outcome: "idle" | "done" | "running" | "queued" | "failed";
}

/** Who is told once the files were made, or could not be. */
export interface RefreshFilesDeps {
  projectId: string;
  onRebuilt: (artifactVersion: string | null) => void;
  onStale: () => void;
}

/** What ``useLeaveGuard`` hands the page: the open dialog and its answers. */
export interface LeaveGuard {
  asking: boolean;
  stay: () => void;
  leave: () => Promise<void>;
}

/** One slide-1 cover pick at the workflow lock version read. */
export interface CoverPickInput {
  projectId: string;
  assetId: string;
}

/** Hide a saved cover from the choices, or offer it again. */
export interface CoverHiddenInput {
  assetId: string;
  hidden: boolean;
}

/** The covers shown, the chosen one, and whether a change is still running. */
export interface SavedCoverStops {
  ids: readonly string[];
  selectedId: string | null;
  settling: boolean;
}

/** Where the keyboard is among the saved covers, and how it moves. */
export interface SavedCoverFocus {
  /** The one cover the Tab key stops at. */
  tabStopId: string | undefined;
  onVisit: (id: string) => void;
  onKeyDown: (event: KeyboardEvent<HTMLElement>) => void;
  /** Focus what the selector finds once the change has settled (null: nothing). */
  focusAfter: (selector: string | null) => void;
}

/** Hiding a saved cover: the last one hidden can come back. */
export interface SavedCoverHiding {
  hide: (assetId: string) => void;
  undo: () => void;
  hiddenId: string | null;
  pending: boolean;
  failed: boolean;
}

/** The request that hides a cover, and who is told about it. */
export interface SavedCoverHidingDeps {
  change: UseMutationResult<void, Error, CoverHiddenInput>;
  focusAfter: SavedCoverFocus["focusAfter"];
  onHidden: ((assetId: string) => void) | undefined;
}

/** ``useState`` pair holding the publish chat's conversation id. */
export type ConversationIdState = [
  string | null,
  Dispatch<SetStateAction<string | null>>,
];

/** The stream callbacks one publish-chat turn drives. */
export type PublishTurnCallbacks = Pick<
  ChatStream,
  "appendToken" | "setIsStreaming" | "resetStreamingRefs"
>;

/** What sending one publish-chat turn needs. */
export interface SendPublishDeps {
  projectId: string;
  conversationId: string | null;
  isStreaming: boolean;
  stream: ChatStream;
}

/** One stored version of the caption or a LinkedIn post (API field names). */
export interface CopyVersionView {
  version_number: number;
  field: string;
  text: string;
  author_id: string | null;
  author_name: string | null;
  created_at: string;
  restored_from?: number | null;
}

/** One restore of a stored version at the loaded lock version. */
export interface CopyVersionRestoreInput {
  projectId: string;
  lockVersion: number;
  versionNumber: number;
}

/** Where a restore stands. */
export type CopyRestoreStatus =
  | { kind: "idle" }
  | { kind: "restoring"; versionNumber: number }
  | { kind: "error"; errorKey: string };

/** The history of the caption and LinkedIn posts, and its restore. */
export interface CopyHistory {
  versions: readonly CopyVersionView[];
  loading: boolean;
  status: CopyRestoreStatus;
  /** Absent when the page has no lock version to send. */
  restore?: (versionNumber: number) => Promise<void>;
  /** Older versions exist beyond the loaded pages; ``loadMore`` fetches them. */
  hasMore: boolean;
  loadMore: () => void;
}

/** Upload a file from the device into the owner's photo library; its asset id. */
export type UploadLibraryPhoto = (file: File) => Promise<string>;

/** Why an upload failed (``UPLOAD_FAILURE``). */
export type UploadFailure =
  (typeof UPLOAD_FAILURE)[keyof typeof UPLOAD_FAILURE];

/** "Enviar foto": whether the page offers it, its progress and failure cause. */
export interface CoverPhotoUpload {
  available: boolean;
  uploading: boolean;
  failure: UploadFailure | null;
  onFile: (file: File) => Promise<void>;
}

/** What the upload needs: the carousel, the page's library upload, the listed photos and the tick. */
export interface CoverPhotoUploadDeps {
  projectId: string;
  upload: UploadLibraryPhoto | undefined;
  listedIds: readonly string[];
  onListed: (assetId: string) => void;
}

/** The photos to send (none for a cover from the prompt alone) and the owner's direction. */
export interface CoverGenerationInput {
  projectId: string;
  photoIds: readonly string[];
  prompt: string;
}

/** Why a new generation is not allowed now (a cap), or null. */
export type CapReason =
  | "carouselCap"
  | "monthlyCap"
  | "carouselAttempts"
  | "monthlyAttempts"
  | null;

/** The "Gerar capa com Grok" form state and actions. */
export interface CoverGenerateForm {
  data: CoverGenerationsView | undefined;
  loadError: Error | null;
  latest: CoverGenerationsView["generations"][number] | null;
  running: boolean;
  blocked: CapReason;
  canGenerate: boolean;
  selected: readonly string[];
  toggle: (assetId: string) => void;
  /** Tick a newly uploaded photo, unless three are already ticked. */
  add: (assetId: string) => void;
  prompt: string;
  setPrompt: (prompt: string) => void;
  asking: CoverGenerationInput | null;
  cancel: () => void;
  ask: () => void;
  confirm: (describe: (code: string | null) => string) => Promise<void>;
}

/** What decides whether "Gerar capa" is enabled. */
export interface GenerateGate {
  loaded: boolean;
  formReady: boolean;
  running: boolean;
  blocked: CapReason;
}

/** One recommended time of the schedule picker (UTC ISO, Brasília ``HH:MM``). */
export interface ScheduleSlot {
  at: string;
  time: string;
  reason: string;
}

/** One picker day: its label, whether it is among the best, and its times. */
export interface ScheduleSlotDay {
  day: string;
  label: string;
  starred: boolean;
  times: readonly ScheduleSlot[];
}

/**
 * The Instagram schedule of one carousel: its time (from the site or Telegram),
 * the picker's days (loaded once the picker opens), and the actions. ``errorCode``
 * is the server's refusal code of the last action, or null.
 */
export interface InstagramScheduleControls {
  scheduledAt: string | null;
  post: InstagramPost;
  days: readonly ScheduleSlotDay[];
  loadingDays: boolean;
  pending: boolean;
  errorCode: string | null;
  openPicker: () => void;
  schedule: (at: string) => Promise<boolean>;
  unschedule: () => Promise<void>;
}

/** What a person asks of LinkedIn. */
export interface LinkedInAsk {
  /** The text the page shows. */
  text: string;
  /** The moment of a scheduled post; now without it. */
  at?: string;
  /** They looked on LinkedIn after an answer got lost. */
  looked?: boolean;
}

/** Each tells whether it worked. */
export interface LinkedInActions {
  publish: (ask: LinkedInAsk) => Promise<boolean>;
  cancel: () => Promise<boolean>;
  connect: () => Promise<boolean>;
  disconnect: () => Promise<boolean>;
}

/** Publishing one carousel in one language on LinkedIn. */
export interface LinkedInControls extends LinkedInActions {
  /** Undefined until the server answered. */
  standing: LinkedInStanding | undefined;
  /** Something of it is on its way to the server. */
  pending: boolean;
  /** Why the last action was refused. */
  problem: LinkedInProblem | null;
}

/** Where the calls go, and what runs them. */
export interface LinkedInCalls {
  path: string;
  /** The same with the language. */
  url: string;
  language: ViewerLanguage;
  run: (action: () => Promise<unknown>) => Promise<boolean>;
}

/** How the return from LinkedIn went; both null while it is under way. */
export interface LinkedInReturnState {
  /** The connected profile. */
  name: string | null;
  problem: LinkedInProblem | null;
}
