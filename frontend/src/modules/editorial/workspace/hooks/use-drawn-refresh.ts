import { useEffect, useRef } from "react";
import { usePersonalDeployment } from "@/components/providers";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { DrawnRefreshDeps } from "./types";

/**
 * Read what a company's slides draw when a run ends at a review.
 *
 * Live events carry the new copy but not ``drawn_slides``, which only the GET
 * computes. Only that field is taken from the answer, so a late answer never undoes
 * a newer event.
 */
export function useDrawnRefresh({
  projectId,
  state,
  setState,
  read,
}: DrawnRefreshDeps): void {
  const personal = usePersonalDeployment();
  const status = state?.phase_status;
  const ranRef = useRef(false);
  useEffect(() => {
    if (status === WORKFLOW_PHASE_STATUS.IN_PROGRESS) {
      ranRef.current = true;
      return;
    }
    if (personal || !status || !ranRef.current) {
      return;
    }
    ranRef.current = false;
    void read(projectId).then((fresh) => {
      if (!fresh) {
        return;
      }
      setState((current) =>
        current?.project_id === fresh.project_id
          ? { ...current, drawn_slides: fresh.drawn_slides }
          : current,
      );
    });
  }, [personal, projectId, read, setState, status]);
}
