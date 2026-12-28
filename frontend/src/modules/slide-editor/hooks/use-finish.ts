import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import type { SlideEditorState, SlideRefusal } from "@/schemas/slide-editor";
import {
  FINISH_FAILED,
  FINISH_OUTCOMES,
  FINISH_REFUSALS,
  REFUSAL_CODES,
  STAGE,
} from "../constants";
import { isBusy, isDraftChanged, refusalCode, refusalOf } from "../lib/refusal";
import { areReady } from "../lib/pictures";
import { changedSlides } from "../lib/slides";
import type { FinishControls } from "../types";
import { finishSlides } from "./use-slide-queries";
import type { FinishInput } from "./types";

/** Whether the final files exist, so that saving is all that is left to do. */
function isFinished({ editing }: FinishInput): boolean {
  return editing.server.stage === STAGE.FINISHED;
}

/** Whether a finished carousel is still as its files show it. */
function isUnchanged(input: FinishInput): boolean {
  const { editing, filesPending } = input;
  const { server, slides } = editing;
  return (
    isFinished(input) &&
    !server.changed &&
    !filesPending &&
    changedSlides(server.slides, slides).length === 0
  );
}

/** Whether every slide is approved with its picture and nothing else is in the way. */
function isReady(input: FinishInput): boolean {
  const { editing, running, pictures } = input;
  return (
    !running &&
    areReady(pictures) &&
    (isFinished(input) || editing.slides.every((slide) => slide.approved))
  );
}

function slideOf(refusal: SlideRefusal | null): number | null {
  return refusal?.slide_index ?? refusal?.issues[0]?.slide_index ?? null;
}

/**
 * Says why finishing was refused, and shows the slide it is about. Everything was saved
 * before the request, so a draft that changed meanwhile is opened and nothing is lost.
 */
function useExplain(
  { editing, onBusy, show }: FinishInput,
  setRefused: (key: string) => void,
): (error: unknown) => Promise<void> {
  const { loadNewer } = editing;
  return useCallback(
    async (error) => {
      if (isDraftChanged(error)) {
        await loadNewer(false);
        setRefused(REFUSAL_CODES.DRAFT_CHANGED);
        return;
      }
      if (isBusy(error)) {
        onBusy();
        return;
      }
      const slide = slideOf(refusalOf(error));
      if (slide !== null) {
        show(slide);
      }
      const code = refusalCode(error);
      const known = code !== null && FINISH_REFUSALS.has(code);
      setRefused(known ? code : FINISH_FAILED);
    },
    [loadNewer, onBusy, show, setRefused],
  );
}

/**
 * Saves what is left. A finished carousel needs no more than that, so its changes are
 * approved with it; a slide the checks hold is shown, and there is nothing to finish.
 */
function useSaveLast(
  input: FinishInput,
): () => Promise<SlideEditorState | null> {
  const { save, approveAll, heldSlide } = input.editing;
  const { show } = input;
  const finished = isFinished(input);
  return useCallback(async () => {
    if (finished) {
      approveAll();
    }
    const saved = await save();
    const held = finished ? heldSlide() : null;
    if (held !== null) {
      show(held);
      return null;
    }
    return saved;
  }, [finished, approveAll, save, heldSlide, show]);
}

/** Save what is left and make the final files, or go on with the carousel. */
export function useFinish(input: FinishInput): FinishControls {
  const { projectId, onReload, onDecided } = input;
  const saveLast = useSaveLast(input);
  const router = useRouter();
  const [finishing, setFinishing] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  const explain = useExplain(input, setRefused);

  const finish = useCallback(async (): Promise<void> => {
    setFinishing(true);
    setRefused(null);
    try {
      const saved = await saveLast();
      const made = saved && (await finishSlides(projectId, saved));
      if (made && made.outcome !== FINISH_OUTCOMES.REVIEW_CONTINUES) {
        onReload(made.outcome);
      } else if (made && onDecided) {
        onDecided();
      } else if (made) {
        router.push(DASHBOARD_ROUTES.CREATE_WORKSPACE(projectId));
      }
    } catch (error) {
      await explain(error);
    } finally {
      setFinishing(false);
    }
  }, [saveLast, projectId, onReload, onDecided, router, explain]);

  const unchanged = isUnchanged(input);
  return {
    finishing,
    refused,
    ready: isReady(input) && !unchanged,
    unchanged,
    finished: isFinished(input),
    finish: () => void finish(),
  };
}
