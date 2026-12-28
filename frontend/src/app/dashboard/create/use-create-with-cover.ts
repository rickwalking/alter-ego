import { useCallback, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { useQueryClient } from "@tanstack/react-query";
import { buildCarouselCreateRequest } from "@/app/dashboard/create/helpers";
import { createErrorMessage } from "@/app/dashboard/create/create-error-message";
import {
  wantsNewCover,
  type CreateCarouselFormState,
} from "@/app/dashboard/create/types";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { useCreateCarousel } from "@/modules/editorial";
import {
  apiErrorCode,
  generationErrorKey,
  savedCoverKeys,
  useStartCoverGeneration,
} from "@/modules/publishing";

/** A carousel that was created while its new cover was refused. */
export interface CoverRefused {
  projectId: string;
  reason: string;
}

export interface CreateWithCover {
  submit: (form: CreateCarouselFormState) => Promise<void>;
  /** From the first request until the new carousel is on the screen. */
  pending: boolean;
  error: string | null;
  clearError: () => void;
  refused: CoverRefused | null;
  open: (projectId: string) => void;
}

/** Opens a carousel, and tells for how long the page is on its way. */
function useOpenCarousel(): Pick<CreateWithCover, "open"> & {
  opening: boolean;
} {
  const router = useRouter();
  const [opening, startOpening] = useTransition();
  const open = useCallback(
    (projectId: string): void =>
      startOpening(() => {
        router.push(DASHBOARD_ROUTES.CREATE_WORKSPACE(projectId));
      }),
    [router],
  );
  return { opening, open };
}

/**
 * Create the carousel, then ask for its new cover when the owner chose one.
 * The cover needs the carousel to exist, so a refused cover leaves a created
 * carousel: it is reported with its reason instead of offering a second create.
 */
export function useCreateWithCover(): CreateWithCover {
  const t = useTranslations("create");
  const tCover = useTranslations("publish.coverPicker.generate");
  const queryClient = useQueryClient();
  const { mutateAsync: create, isPending: creating } = useCreateCarousel();
  const { mutateAsync: generate, isPending: generating } =
    useStartCoverGeneration();
  const { opening, open } = useOpenCarousel();
  const [error, setError] = useState<string | null>(null);
  const [refused, setRefused] = useState<CoverRefused | null>(null);
  const submit = async (form: CreateCarouselFormState): Promise<void> => {
    setError(null);
    let projectId: string;
    try {
      projectId = (await create(buildCarouselCreateRequest(form))).id;
    } catch (err) {
      setError(createErrorMessage(err, t));
      void queryClient.invalidateQueries({ queryKey: savedCoverKeys.all });
      return;
    }
    void queryClient.invalidateQueries({ queryKey: savedCoverKeys.all });
    if (wantsNewCover(form)) {
      try {
        await generate({
          projectId,
          photoIds: [form.hookAssetId],
          prompt: form.coverPrompt.trim(),
        });
      } catch (err) {
        const reason = tCover(generationErrorKey(apiErrorCode(err)));
        setRefused({ projectId, reason });
        return;
      }
    }
    open(projectId);
  };
  return {
    submit,
    pending: creating || generating || opening,
    error,
    clearError: useCallback(() => setError(null), []),
    refused,
    open,
  };
}
