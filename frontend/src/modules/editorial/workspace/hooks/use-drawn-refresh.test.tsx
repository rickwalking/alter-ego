import { useState } from "react";
import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import type { EditorialWorkflowState } from "@/modules/editorial/workspace/types-ai";
import { useDrawnRefresh } from "./use-drawn-refresh";

/** Gherkin: tests/features/review-as-drawn-ae0706.feature. */

const NEW = [
  { slide_index: 2, sentence_pt: "", sentence_en: "", source: "new source" },
];
const OLD = [{ ...NEW[0], source: "old source" }];

function state(status: string, extra: object = {}): EditorialWorkflowState {
  return {
    project_id: "p1",
    current_phase: "content",
    phase_status: status,
    drawn_slides: OLD,
    ...extra,
  } as unknown as EditorialWorkflowState;
}

function render(
  first: string,
  answer: EditorialWorkflowState | null,
  personal = false,
) {
  const read = vi.fn().mockResolvedValue(answer);
  const hook = renderHook(
    () => {
      const [current, setState] = useState<EditorialWorkflowState | null>(
        state(first),
      );
      useDrawnRefresh({ projectId: "p1", state: current, setState, read });
      return { current, setState };
    },
    {
      wrapper: ({ children }) => (
        <DeploymentProvider personal={personal}>{children}</DeploymentProvider>
      ),
    },
  );
  const change = (status: string, extra?: object) =>
    act(async () => {
      hook.result.current.setState(state(status, extra));
      await Promise.resolve();
    });
  return { hook, read, change };
}

describe("useDrawnRefresh", () => {
  /** Scenario: New slides show their own source without a reload */
  it("reads the drawn parts when a run reaches its review", async () => {
    const answer = state("in_progress", { drawn_slides: NEW, lock_version: 1 });
    const { hook, change } = render("in_progress", answer);
    await change("awaiting_human", { lock_version: 2 });
    await waitFor(() =>
      expect(hook.result.current.current?.drawn_slides).toEqual(NEW),
    );
    expect(hook.result.current.current).toMatchObject({
      phase_status: "awaiting_human",
      lock_version: 2,
    });
  });

  it("reads once per run, and not for a page opened at a review", async () => {
    const { read, change } = render("awaiting_human", state("awaiting_human"));
    await change("awaiting_human");
    expect(read).not.toHaveBeenCalled();
    await change("in_progress");
    await change("awaiting_human");
    await change("awaiting_human");
    expect(read).toHaveBeenCalledTimes(1);
  });

  it("keeps the page as it is without an answer or for another carousel", async () => {
    for (const answer of [
      null,
      state("awaiting_human", { project_id: "p2", drawn_slides: NEW }),
    ]) {
      const { hook, read, change } = render("in_progress", answer);
      await change("awaiting_human");
      expect(read).toHaveBeenCalledTimes(1);
      expect(hook.result.current.current?.drawn_slides).toEqual(OLD);
    }
  });

  /** Scenario: A carousel that draws only its copy is reviewed as before */
  it("reads nothing in the personal studio", async () => {
    const { read, change } = render("in_progress", state("x"), true);
    await change("awaiting_human");
    expect(read).not.toHaveBeenCalled();
  });
});
