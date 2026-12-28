import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useLoadState } from "./use-load-state";
import { usePressed } from "./use-pressed";
import { useSingleFlight } from "./use-single-flight";

const FAILURE = "no answer";

describe("useLoadState", () => {
  // Scenario: The first load shows the shape of the content
  it("starts as a first load", () => {
    const { result } = renderHook(() => useLoadState());
    expect(result.current).toMatchObject({ loading: true, refreshing: false });
  });

  // Scenario: A refresh keeps the content on the screen
  it("calls later reads refreshes once content has arrived", () => {
    const { result } = renderHook(() => useLoadState());
    act(() => result.current.finish(true));
    expect(result.current).toMatchObject({ loading: false, refreshing: false });
    act(() => result.current.begin());
    expect(result.current).toMatchObject({ loading: false, refreshing: true });
  });

  // Scenario: A failed load is not a loading sign
  it("is a first load again when the first read failed", () => {
    const { result } = renderHook(() => useLoadState());
    act(() => result.current.finish(false));
    expect(result.current.loading).toBe(false);
    act(() => result.current.begin());
    expect(result.current).toMatchObject({ loading: true, refreshing: false });
  });

  // Scenario: A failed refresh keeps the content and says so
  it("remembers the content after a failed refresh", () => {
    const { result } = renderHook(() => useLoadState());
    act(() => result.current.finish(true));
    act(() => result.current.finish(false));
    act(() => result.current.begin());
    expect(result.current.refreshing).toBe(true);
  });
});

describe("useSingleFlight", () => {
  // Scenario: Pressing twice sends one request
  it("refuses a second press before the first paint", async () => {
    const { result } = renderHook(() => useSingleFlight());
    let answer: () => void = () => undefined;
    const work = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          answer = resolve;
        }),
    );
    act(() => {
      void result.current.run("a", work);
      void result.current.run("b", work);
    });
    expect(work).toHaveBeenCalledTimes(1);
    expect(result.current.pending).toBe("a");
    await act(async () => {
      answer();
      await Promise.resolve();
    });
    expect(result.current.pending).toBeNull();
  });

  // Scenario: An error brings the button back
  it("opens again when the work fails, and passes the error on", async () => {
    const { result } = renderHook(() => useSingleFlight());
    await act(async () => {
      await expect(
        result.current.run("a", () => Promise.reject(new Error(FAILURE))),
      ).rejects.toThrow(FAILURE);
    });
    expect(result.current.pending).toBeNull();
    const again = vi.fn(() => Promise.resolve());
    await act(() => result.current.run("a", again));
    expect(again).toHaveBeenCalledOnce();
  });
});

// Scenario: Only the pressed button looks busy
describe("usePressed", () => {
  const show = () =>
    renderHook(({ busy }) => usePressed(busy), {
      initialProps: { busy: false },
    });

  it("names the pressed button while its work runs", () => {
    const { result, rerender } = show();
    act(() => result.current.press("approve"));
    expect(result.current.pressed).toBeNull();
    rerender({ busy: true });
    expect(result.current.pressed).toBe("approve");
  });

  it("forgets the button when the work ends", () => {
    const { result, rerender } = show();
    act(() => result.current.press("approve"));
    rerender({ busy: true });
    rerender({ busy: false });
    rerender({ busy: true });
    expect(result.current.pressed).toBeNull();
  });
});
