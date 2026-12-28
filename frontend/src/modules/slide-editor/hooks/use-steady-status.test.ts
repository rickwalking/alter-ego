/** Gherkin: tests/features/loading-signs-editor-ae0769.feature */
import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SAVE_STATUS, SAVING_SHOWS_MS } from "../constants";
import type { SaveStatus } from "../types";
import { useSteadyStatus } from "./use-steady-status";

const { SAVED, SAVING, FAILED } = SAVE_STATUS;
const SHORT_MS = 50;

function shown(): {
  is: () => SaveStatus;
  becomes: (status: SaveStatus) => void;
} {
  const { result, rerender } = renderHook(
    ({ status }: { status: SaveStatus }) => useSteadyStatus(status),
    { initialProps: { status: SAVED as SaveStatus } },
  );
  return {
    is: () => result.current,
    becomes: (status) => rerender({ status }),
  };
}

const wait = (time: number): void =>
  act(() => {
    vi.advanceTimersByTime(time);
  });

beforeEach(() => {
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
});

// Scenario: A very short save does not flicker
it("shows a short save for the least time", () => {
  const status = shown();
  status.becomes(SAVING);
  expect(status.is()).toBe(SAVING);
  wait(SHORT_MS);
  status.becomes(SAVED);
  expect(status.is()).toBe(SAVING);
  wait(SAVING_SHOWS_MS - SHORT_MS - 1);
  expect(status.is()).toBe(SAVING);
  wait(1);
  expect(status.is()).toBe(SAVED);
});

// Scenario: A very short save does not flicker
it("adds nothing to a save that took its time", () => {
  const status = shown();
  status.becomes(SAVING);
  wait(SAVING_SHOWS_MS + SHORT_MS);
  status.becomes(SAVED);
  wait(0);
  expect(status.is()).toBe(SAVED);
});

// Scenario: A change that is not saved
it("tells a failure at once", () => {
  const status = shown();
  status.becomes(SAVING);
  status.becomes(FAILED);
  expect(status.is()).toBe(FAILED);
});
