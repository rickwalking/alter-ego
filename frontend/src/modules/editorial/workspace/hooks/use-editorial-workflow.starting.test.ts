/** Gherkin: tests/features/small-studio-fixes-ae0785.feature */
import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import { authenticatedFetch } from "@/lib/authenticated-fetch";
import { useEditorialWorkflow } from "./use-editorial-workflow";

vi.mock("@/lib/authenticated-fetch", () => ({ authenticatedFetch: vi.fn() }));

const PROJECT = "project-1";
const STATE_URL = API_ENDPOINTS.CAROUSEL_WORKFLOW_STATE(PROJECT);
const START_URL = API_ENDPOINTS.CAROUSEL_WORKFLOW_START(PROJECT);
const INPUT = { topic: "Agents", audience: "Devs", brief: "", sources: [] };
const request = vi.mocked(authenticatedFetch);
const reads = (): number =>
  request.mock.calls.filter(([url]) => url === STATE_URL).length;
let answerStart: (response: Response) => void;

beforeEach(() => {
  request.mockImplementation((url) =>
    url === START_URL
      ? new Promise((resolve) => {
          answerStart = resolve;
        })
      : Promise.resolve(Response.json({}, { status: 404 })),
  );
});

function starting() {
  const { result } = renderHook(() =>
    useEditorialWorkflow(PROJECT, { initialFetch: false }),
  );
  let started: Promise<unknown> = Promise.resolve();
  act(() => {
    started = result.current.start(INPUT).catch(() => undefined);
  });
  return { result, started };
}

describe("while the start is asked for", () => {
  // Scenario: Nothing is asked for while the start runs
  it("reads no state, and reads it again afterwards", async () => {
    const { result, started } = starting();
    await act(async () => {
      expect(await result.current.refreshState()).toBeNull();
    });
    expect(reads()).toBe(0);
    await act(async () => {
      answerStart(Response.json({ project_id: PROJECT }));
      await started;
      await result.current.refreshState();
    });
    expect(reads()).toBe(1);
  });

  // Scenario: A failed start reads the state again
  it("reads the state once when the start is refused", async () => {
    const { result, started } = starting();
    await act(async () => {
      answerStart(Response.json({ detail: "refused" }, { status: 400 }));
      await started;
    });
    await waitFor(() => expect(result.current.error).toBe("refused"));
    expect(reads()).toBe(1);
  });
});
