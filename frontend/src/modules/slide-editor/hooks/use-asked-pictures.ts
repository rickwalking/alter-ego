import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS, HTTP_STATUS } from "@/constants/api";
import { ApiError, apiCall } from "@/lib/api-client";
import {
  pictureRequestsSchema,
  type PictureRequest,
  type PictureRequests,
} from "@/schemas/slide-picture";
import { refusalCode } from "../lib/refusal";
import { REQUEST_PROBLEMS } from "../look-constants";
import type {
  AskedPictures,
  PictureWish,
  RequestProblem,
  SlideRequest,
} from "../types-picture";

const REQUESTS_KEY = "slide-editor-picture-requests";
const LOOK_AGAIN_MS = 4000;

/** The name of a problem the page has words for. */
export function knownProblem(code: string | null): RequestProblem {
  return REQUEST_PROBLEMS.find((each) => each === code) ?? "failed";
}

function refusedFor(error: unknown): RequestProblem {
  const problem = knownProblem(refusalCode(error));
  const status = error instanceof ApiError ? error.status : null;
  return problem === "failed" && status === HTTP_STATUS.TOO_MANY_REQUESTS
    ? "tooOften"
    : problem;
}

/** Whether the picture is still being made. */
function isUnderWay({ state }: PictureRequest): boolean {
  return state === "reading" || state === "drawing";
}

function askFor(
  projectId: string,
  { slide, ...wanted }: PictureWish,
): Promise<PictureRequests> {
  return apiCall<PictureRequests>(
    API_ENDPOINTS.SLIDE_EDITOR_PICTURE_REQUESTS(projectId),
    pictureRequestsSchema,
    {
      method: HTTP_METHODS.POST,
      body: JSON.stringify({ slide_index: slide, ...wanted }),
    },
  );
}

const requestsKey = (projectId: string): readonly string[] => [
  REQUESTS_KEY,
  projectId,
];

function readRequests(projectId: string): Promise<PictureRequests> {
  return apiCall<PictureRequests>(
    API_ENDPOINTS.SLIDE_EDITOR_PICTURE_REQUESTS(projectId),
    pictureRequestsSchema,
  );
}

const anyUnderWay = (asked: PictureRequests | undefined): boolean =>
  asked?.requests.some(isUnderWay) ?? false;

/**
 * The slides a picture is being made for, once the panel knows of one. It is looked at
 * until it is over, also when the panel closes.
 */
export function useWishedPictures(projectId: string): readonly number[] {
  const { data } = useQuery({
    queryKey: requestsKey(projectId),
    queryFn: () => readRequests(projectId),
    enabled: ({ state }) => anyUnderWay(state.data),
    refetchInterval: LOOK_AGAIN_MS,
  });
  return (data?.requests ?? [])
    .filter(isUnderWay)
    .map(({ slide_index }) => slide_index);
}

/** The pictures asked for on the slides, looked at again while one is being made. */
export function useAskedPictures(projectId: string): AskedPictures {
  const queryKey = requestsKey(projectId);
  const queries = useQueryClient();
  const { data, isError, refetch } = useQuery({
    queryKey,
    queryFn: () => readRequests(projectId),
    refetchOnMount: "always",
    refetchInterval: ({ state }) =>
      anyUnderWay(state.data) ? LOOK_AGAIN_MS : false,
  });
  const { mutateAsync, isPending, error } = useMutation({
    mutationFn: (wish: PictureWish) => askFor(projectId, wish),
    onSuccess: (answer) => queries.setQueryData(queryKey, answer),
  });
  return {
    asked: data,
    unread: isError && data === undefined,
    sending: isPending,
    refused: error === null ? null : refusedFor(error),
    ask: (wish) =>
      mutateAsync(wish).then(
        () => true,
        () => false,
      ),
    readAgain: () => void refetch(),
  };
}

/** The request with what the page shows of it; none when there is no news. */
function newsOf(
  request: PictureRequest | null,
): Pick<SlideRequest, "request" | "underWay" | "takesWish" | "wish"> {
  if (request === null) {
    return { request, underWay: false, takesWish: true, wish: "" };
  }
  const underWay = isUnderWay(request);
  const takesWish = !underWay && request.state !== "ready";
  return { request, underWay, takesWish, wish: request.wish };
}

/** What came of the wish for one slide, until its picture is on the slide. */
export function useSlideRequest(
  { requests, style }: PictureRequests,
  slide: number,
  shown: string | null,
): SlideRequest {
  const [settled, setSettled] = useState<string | null>(null);
  const newest = requests.find((each) => each.slide_index === slide);
  if (newest === undefined) {
    return { ...newsOf(null), style, settle: () => setSettled(null) };
  }
  const isUsed = newest.picture !== null && newest.picture === shown;
  const isOld = isUsed || newest.id === settled;
  return {
    ...newsOf(isOld ? null : newest),
    style: newest.style,
    settle: () => setSettled(newest.id),
  };
}
