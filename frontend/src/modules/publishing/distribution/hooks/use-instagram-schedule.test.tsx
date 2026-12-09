import { afterEach, describe, expect, it, vi } from "vitest";
import { act, renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement, type ReactNode } from "react";
import { useInstagramSchedule } from "./use-instagram-schedule";

/** Gherkin: tests/features/instagram-schedule-from-publish-page-ae0643.feature. */

const PROJECT_ID = "proj-1";
const AT = "2026-12-11T21:00:00Z";
const SLOTS = {
  days: [
    {
      day: "2026-12-11",
      label: "Sex 11/12",
      starred: true,
      times: [{ at: AT, time: "18:00", reason: "seguidores" }],
    },
  ],
};

function wrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return function Wrapper({ children }: { children: ReactNode }) {
    return createElement(QueryClientProvider, { client }, children);
  };
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

interface Server {
  scheduledAt: string | null;
  refusal: string | null;
}

function mockServer(server: Server): ReturnType<typeof vi.fn> {
  const fetchMock = vi.fn(
    (url: string, init?: RequestInit): Promise<Response> => {
      const method = init?.method ?? "GET";
      if (url.endsWith("/slots")) {
        return Promise.resolve(json(SLOTS));
      }
      if (url.endsWith("/status")) {
        return Promise.resolve(
          json({ state: "unpublished", scheduled_at: server.scheduledAt }),
        );
      }
      if (server.refusal) {
        return Promise.resolve(json({ detail: server.refusal }, 422));
      }
      if (method === "DELETE") {
        server.scheduledAt = null;
        return Promise.resolve(new Response(null, { status: 204 }));
      }
      const body = JSON.parse(init?.body as string) as { scheduled_at: string };
      server.scheduledAt = body.scheduled_at;
      return Promise.resolve(json({ scheduled_at: server.scheduledAt }));
    },
  );
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

function renderSchedule() {
  return renderHook(() => useInstagramSchedule(PROJECT_ID), {
    wrapper: wrapper(),
  });
}

describe("useInstagramSchedule (AE-0643)", () => {
  /** Scenario: Schedule a recommended slot */
  it("loads the slots once the picker opens, then schedules", async () => {
    const fetchMock = mockServer({ scheduledAt: null, refusal: null });
    const { result } = renderSchedule();
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(
      fetchMock.mock.calls.some(([url]) => String(url).endsWith("/slots")),
    ).toBe(false);
    act(() => result.current.openPicker());
    await waitFor(() => expect(result.current.days).toHaveLength(1));
    let ok = false;
    await act(async () => {
      ok = await result.current.schedule(AT);
    });
    expect(ok).toBe(true);
    await waitFor(() => expect(result.current.scheduledAt).toBe(AT));
    const put = fetchMock.mock.calls.find(
      (call) => (call[1] as RequestInit | undefined)?.method === "PUT",
    );
    expect(String(put?.[0])).toContain("/publish/instagram/schedule");
  });

  /** Scenario: A refused schedule says why */
  it("reports the refusal code", async () => {
    mockServer({ scheduledAt: null, refusal: "schedule_time_past" });
    const { result } = renderSchedule();
    let ok = true;
    await act(async () => {
      ok = await result.current.schedule(AT);
    });
    expect(ok).toBe(false);
    expect(result.current.errorCode).toBe("schedule_time_past");
  });

  /** Scenario: Cancel a schedule */
  it("cancels and shows the carousel unscheduled", async () => {
    mockServer({ scheduledAt: AT, refusal: null });
    const { result } = renderSchedule();
    await waitFor(() => expect(result.current.scheduledAt).toBe(AT));
    await act(async () => {
      await result.current.unschedule();
    });
    await waitFor(() => expect(result.current.scheduledAt).toBeNull());
    expect(result.current.errorCode).toBeNull();
  });

  /** Scenario: A refused schedule says why */
  it("reports a refused cancel", async () => {
    mockServer({ scheduledAt: null, refusal: "not_scheduled" });
    const { result } = renderSchedule();
    await act(async () => {
      await result.current.unschedule();
    });
    expect(result.current.errorCode).toBe("not_scheduled");
  });
});
