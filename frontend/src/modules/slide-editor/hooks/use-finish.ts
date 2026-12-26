import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import type { SlideRefusal } from "@/schemas/slide-editor";
import {
  FINISH_FAILED,
  FINISH_OUTCOMES,
  FINISH_REFUSALS,
  STAGE,
} from "../constants";
import { isBusy, isDraftChanged, refusalCode, refusalOf } from "../lib/refusal";
import { changedSlides } from "../lib/slides";
import type { FinishControls, SlideEditing } from "../types";
import { finishSlides } from "./use-slide-queries";
import type { FinishInput } from "./types";

/** Whether a finished carousel is still as its files show it. */
function isUnchanged({ server, slides }: SlideEditing): boolean {
  return (
    server.stage === STAGE.FINISHED &&
    !server.changed &&
    !server.files_pending &&
    changedSlides(server.slides, slides).length === 0
  );
}

/** Whether every slide is approved and nothing else is in the way. */
function isReady({ editing, running }: FinishInput): boolean {
  const { server, slides } = editing;
  return (
    !running &&
    server.stage !== STAGE.PICTURES &&
    slides.every((slide) => slide.approved)
  );
}

function slideOf(refusal: SlideRefusal | null): number | null {
  return refusal?.slide_index ?? refusal?.issues[0]?.slide_index ?? null;
}

/** Says why finishing was refused, and shows the slide it is about. */
function useExplain(
  { editing, onBusy, show }: FinishInput,
  setRefused: (key: string) => void,
): (error: unknown) => void {
  const { meetConflict } = editing;
  return useCallback(
    (error) => {
      if (isDraftChanged(error)) {
        meetConflict();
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
    [meetConflict, onBusy, show, setRefused],
  );
}

/** Save what is left and make the final files, or go on with the carousel. */
export function useFinish(input: FinishInput): FinishControls {
  const { projectId, editing, onReload } = input;
  const { save } = editing;
  const router = useRouter();
  const [finishing, setFinishing] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  const explain = useExplain(input, setRefused);

  const finish = useCallback(async (): Promise<void> => {
    setFinishing(true);
    setRefused(null);
    try {
      const saved = await save();
      const made = saved && (await finishSlides(projectId, saved));
      if (made && made.outcome !== FINISH_OUTCOMES.REVIEW_CONTINUES) {
        onReload(made.outcome);
      } else if (made) {
        router.push(DASHBOARD_ROUTES.CREATE_WORKSPACE(projectId));
      }
    } catch (error) {
      explain(error);
    } finally {
      setFinishing(false);
    }
  }, [save, projectId, onReload, router, explain]);

  const unchanged = isUnchanged(editing);
  return {
    finishing,
    refused,
    ready: isReady(input) && !unchanged,
    unchanged,
    finish: () => void finish(),
  };
}
