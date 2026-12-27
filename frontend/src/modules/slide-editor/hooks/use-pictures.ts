import {
  useInfiniteQuery,
  useMutation,
  type InfiniteData,
  type UseInfiniteQueryResult,
} from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { ApiError, apiCall, apiUpload } from "@/lib/api-client";
import {
  keptPictureSchema,
  pictureChoicesSchema,
  type KeptPicture,
  type PictureChoice,
  type PictureChoices,
} from "@/schemas/slide-picture";
import { smallerPhoto } from "../lib/smaller-photo";
import { PICTURE_PROBLEMS } from "../look-constants";
import type {
  KeepingPicture,
  PictureDialogProps,
  PictureProblem,
  PictureSource,
} from "../types-picture";

const CHOICES_KEY = "slide-editor-picture-choices";
const FILE_FIELD = "file";

/** The pictures of one place, read again each time the list opens. */
export function usePictureChoices(
  projectId: string,
  source: PictureSource,
): UseInfiniteQueryResult<InfiniteData<PictureChoices>> {
  return useInfiniteQuery({
    queryKey: [CHOICES_KEY, projectId, source],
    queryFn: ({ pageParam }) =>
      apiCall<PictureChoices>(
        API_ENDPOINTS.SLIDE_EDITOR_PICTURE_CHOICES(projectId, {
          source,
          offset: pageParam,
        }),
        pictureChoicesSchema,
      ),
    initialPageParam: 0,
    getNextPageParam: (page) => page.next_offset,
    refetchOnMount: "always",
    refetchOnWindowFocus: false,
    retry: false,
  });
}

async function keep(
  projectId: string,
  wanted: PictureChoice | File,
): Promise<KeptPicture> {
  if (wanted instanceof File) {
    const form = new FormData();
    form.append(FILE_FIELD, await smallerPhoto(wanted));
    return apiUpload(
      API_ENDPOINTS.SLIDE_EDITOR_PICTURE_UPLOAD(projectId),
      keptPictureSchema,
      form,
    );
  }
  const { carousel_id, name } = wanted;
  return apiCall<KeptPicture>(
    API_ENDPOINTS.SLIDE_EDITOR_PICTURE_KEEP(projectId),
    keptPictureSchema,
    {
      method: HTTP_METHODS.POST,
      body: JSON.stringify({ carousel_id, name }),
    },
  );
}

function problemOf(error: unknown): PictureProblem {
  const status = error instanceof ApiError ? error.status : null;
  const detail = error instanceof ApiError ? error.detail : null;
  const names = Object.keys(PICTURE_PROBLEMS) as PictureProblem[];
  const known = names.find((name) => {
    const codes: readonly unknown[] = PICTURE_PROBLEMS[name];
    return codes.includes(detail) || codes.includes(status);
  });
  return known ?? "failed";
}

/** Has the carousel keep a picture, and says which one or why not. */
export function useKeepPicture({
  projectId,
  onKept,
}: Omit<PictureDialogProps, "chosen">): KeepingPicture {
  const { mutate, isPending, error } = useMutation({
    mutationFn: (wanted: PictureChoice | File) => keep(projectId, wanted),
    onSuccess: ({ picture }) => onKept(picture),
  });
  return {
    busy: isPending,
    problem: error === null ? null : problemOf(error),
    choose: mutate,
    send: mutate,
  };
}
