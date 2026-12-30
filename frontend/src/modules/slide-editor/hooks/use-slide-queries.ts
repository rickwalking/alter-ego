import {
  keepPreviousData,
  useQuery,
  useQueryClient,
  type UseQueryResult,
} from "@tanstack/react-query";
import { useCallback, useMemo, useState } from "react";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { apiCall } from "@/lib/api-client";
import {
  finishSlidesSchema,
  slideDrawingSchema,
  slideEditorSchema,
  slideIssuesSchema,
  slideSuggestionSchema,
  slideVersionSlidesSchema,
  slideVersionsSchema,
  startPicturesSchema,
  type FinishSlides,
  type SlideDrawing,
  type SlideEditorState,
  type SlideIssue,
  type SlideSuggestion,
  type SlideVersion,
  type SlideVersionSlides,
  type SlideWork,
  type StartPictures,
} from "@/schemas/slide-editor";
import {
  REFUSAL_CODES,
  RUNNING_POLL_MS,
  WAITING_EDITS_POLL_MS,
} from "../constants";
import { pageFonts, takeApart } from "../lib/drawing";
import { areComing } from "../lib/pictures";
import { refusalOf } from "../lib/refusal";
import type { DrawingQuery, WaitingEditsProps } from "../types";
import type { DrawingRequest, RewordInput } from "./types";

const EDITOR_KEY = "slide-editor";
const DRAWING_KEY = "drawing";
const VERSIONS_KEY = "versions";
const WAITING_KEY = "waiting";
const READABILITY_KEY = "readability";
const DRAWING_CACHE_MS = 60_000;

const editorKey = (projectId: string): readonly string[] => [
  EDITOR_KEY,
  projectId,
];

/** Whether something is on the way that a person did not do on this page. */
function isMoving(data: SlideEditorState | undefined): boolean {
  return (
    data !== undefined &&
    (data.running ||
      (data.files_pending && data.files !== "missing") ||
      areComing(data.pictures))
  );
}

/** The saved slides of a carousel; asked again while they, a run or files are on the way. */
function useSlideEditorQuery(
  projectId: string,
): UseQueryResult<SlideEditorState> {
  return useQuery({
    queryKey: editorKey(projectId),
    queryFn: () => readSlides(projectId),
    refetchInterval: ({ state: { data, error } }) =>
      isMoving(data) || refusalOf(error)?.code === REFUSAL_CODES.NOT_READY
        ? RUNNING_POLL_MS
        : false,
    refetchOnWindowFocus: false,
    refetchOnMount: "always",
    retry: false,
  });
}

/**
 * The saved slides, once they were read for this page. Those read earlier may have moved
 * on, and the API refuses work on them.
 */
export function useCurrentSlides(
  projectId: string,
): Pick<UseQueryResult<SlideEditorState>, "data" | "error" | "refetch"> {
  const { data, error, refetch, isFetchedAfterMount } =
    useSlideEditorQuery(projectId);
  const [isRead, setIsRead] = useState(false);
  if (!isRead && isFetchedAfterMount && !error) {
    setIsRead(true);
  }
  return { data: isRead ? data : undefined, error, refetch };
}

/**
 * Whether saved changes wait in the editor. At the final review the slides count as
 * finished and can still change. Read again now and then, and when the page is looked
 * at, since the editor may be open beside it.
 */
export function useWaitingEdits({
  projectId,
  step,
}: WaitingEditsProps): boolean {
  const { data } = useQuery({
    queryKey: [...editorKey(projectId), WAITING_KEY, step],
    queryFn: () => readSlides(projectId),
    refetchOnMount: "always",
    refetchOnWindowFocus: "always",
    refetchInterval: WAITING_EDITS_POLL_MS,
    retry: false,
  });
  return data?.changed === true;
}

export function readSlides(projectId: string): Promise<SlideEditorState> {
  return apiCall<SlideEditorState>(
    API_ENDPOINTS.SLIDE_EDITOR(projectId),
    slideEditorSchema,
  );
}

export function saveSlides(
  projectId: string,
  seen: SlideEditorState,
  slides: SlideWork[],
): Promise<SlideEditorState> {
  const { revision, based_on } = seen;
  return apiCall<SlideEditorState>(
    API_ENDPOINTS.SLIDE_EDITOR(projectId),
    slideEditorSchema,
    {
      method: HTTP_METHODS.PUT,
      body: JSON.stringify({ revision, based_on, slides }),
    },
  );
}

export function finishSlides(
  projectId: string,
  seen: SlideEditorState,
): Promise<FinishSlides> {
  const { revision, based_on } = seen;
  return apiCall<FinishSlides>(
    API_ENDPOINTS.SLIDE_EDITOR_FINISH(projectId),
    finishSlidesSchema,
    {
      method: HTTP_METHODS.POST,
      body: JSON.stringify({ revision, based_on }),
    },
  );
}

/** Have the pictures made from the slides as they are saved. */
export function startPictures(
  projectId: string,
  seen: SlideEditorState,
): Promise<StartPictures> {
  const { revision, based_on } = seen;
  return apiCall<StartPictures>(
    API_ENDPOINTS.SLIDE_EDITOR_PICTURES(projectId),
    startPicturesSchema,
    {
      method: HTTP_METHODS.POST,
      body: JSON.stringify({ revision, based_on }),
    },
  );
}

/** Ask the writer for other words; nothing is saved by it. */
export function rewordSlide(
  projectId: string,
  { seen, ...asked }: RewordInput,
): Promise<SlideSuggestion> {
  const { revision, based_on } = seen;
  return apiCall<SlideSuggestion>(
    API_ENDPOINTS.SLIDE_EDITOR_REWORD(projectId),
    slideSuggestionSchema,
    {
      method: HTTP_METHODS.POST,
      body: JSON.stringify({ revision, based_on, ...asked }),
    },
  );
}

/** The kept versions, read when the list opens. */
export function useSlideVersions(
  projectId: string,
): UseQueryResult<SlideVersion[]> {
  return useQuery({
    queryKey: [...editorKey(projectId), VERSIONS_KEY],
    queryFn: () =>
      apiCall<SlideVersion[]>(
        API_ENDPOINTS.SLIDE_EDITOR_VERSIONS(projectId),
        slideVersionsSchema,
      ),
    refetchOnMount: "always",
  });
}

export function readVersion(
  projectId: string,
  version: number,
): Promise<SlideVersionSlides> {
  return apiCall<SlideVersionSlides>(
    API_ENDPOINTS.SLIDE_EDITOR_VERSION(projectId, version),
    slideVersionSlidesSchema,
  );
}

function readDrawing(request: DrawingRequest): Promise<SlideDrawing> {
  const path = API_ENDPOINTS.SLIDE_EDITOR_DRAWING(
    request.projectId,
    request.language,
  );
  const query =
    request.version === null ? "" : `?version=${String(request.version)}`;
  return apiCall<SlideDrawing>(`${path}${query}`, slideDrawingSchema);
}

/**
 * The drawing of the saved slides; the earlier one stays until the next arrives. While
 * pictures are made it is asked for again, so that each one shows once it is there.
 */
export function useDrawing(request: DrawingRequest): DrawingQuery {
  const { projectId } = request;
  const { data, isError, refetch } = useQuery({
    queryKey: [...editorKey(projectId), DRAWING_KEY, request],
    queryFn: () => readDrawing(request),
    placeholderData: keepPreviousData,
    staleTime: Infinity,
    refetchInterval: request.coming ? RUNNING_POLL_MS : false,
    refetchOnMount: "always",
    gcTime: DRAWING_CACHE_MS,
  });
  const drawing = useMemo(
    () => (data ? takeApart(data, pageFonts()) : null),
    [data],
  );
  const retry = useCallback(() => void refetch(), [refetch]);
  return { drawing, failed: isError, retry };
}

export const readabilityKey = (projectId: string): readonly string[] => [
  ...editorKey(projectId),
  READABILITY_KEY,
];

/** The texts of a saved slide that cannot be read on what is behind them. */
export function readReadability(
  projectId: string,
  place: { slide: number; language: string },
): Promise<SlideIssue[]> {
  return apiCall<SlideIssue[]>(
    API_ENDPOINTS.SLIDE_EDITOR_READABILITY(projectId, place),
    slideIssuesSchema,
  );
}

/** Keeps the last answer of the API as what the page reads. */
export function useStoreSlides(
  projectId: string,
): (state: SlideEditorState) => void {
  const client = useQueryClient();
  return useCallback(
    (state) => client.setQueryData(editorKey(projectId), state),
    [client, projectId],
  );
}
