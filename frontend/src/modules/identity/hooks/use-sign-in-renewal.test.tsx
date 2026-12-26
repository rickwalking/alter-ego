/**
 * Gherkin: tests/features/sign-in-renewal-ae0712.feature
 */
import { act, fireEvent, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { reportFrameActivity } from "@/lib/user-activity";
import { submitPasswordChange } from "../lib/change-password";
import { postLogout } from "../queries";
import { useSignInRenewal } from "./use-sign-in-renewal";

const RENEW = "/api/auth/renew";
const MINUTE = 60_000;
const VALUES = {
  current: "old-pass-12345",
  next: "new-pass-12345",
  confirm: "",
};

const send = vi.fn<typeof fetch>();

function done(): Promise<Response> {
  return Promise.resolve(new Response(null, { status: 204 }));
}

function renewals(): RequestInit[] {
  return send.mock.calls
    .filter(([url]) => url === RENEW)
    .map(([, options]) => options ?? {});
}

async function pass(time: number): Promise<void> {
  await act(() => vi.advanceTimersByTimeAsync(time));
}

beforeEach(() => {
  vi.useFakeTimers();
  send.mockReset().mockImplementation(done);
  vi.stubGlobal("fetch", send);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("useSignInRenewal", () => {
  // Scenario: The first thing a person does renews the session
  it.each([
    ["a click", () => fireEvent.pointerDown(document.body)],
    ["a key", () => fireEvent.keyDown(document.body)],
    ["the wheel", () => fireEvent.wheel(document.body)],
    ["a touch", () => fireEvent.touchStart(document.body)],
    ["work in a frame", () => reportFrameActivity()],
  ])("renews on %s", async (_name, doIt) => {
    renderHook(() => useSignInRenewal());
    doIt();
    doIt();
    await pass(0);
    expect(renewals()).toHaveLength(1);
    expect(renewals()[0]).toMatchObject({
      method: "POST",
      credentials: "include",
    });
  });

  // Scenario: The first thing a person does renews the session
  it("counts a click that the page itself handles", async () => {
    renderHook(() => useSignInRenewal());
    const button = document.body.appendChild(document.createElement("button"));
    button.addEventListener("pointerdown", (event) => event.stopPropagation());
    fireEvent.pointerDown(button);
    button.remove();
    await pass(0);
    expect(renewals()).toHaveLength(1);
  });

  // Scenario: A busy person renews at most every five minutes
  it("waits five minutes between renewals", async () => {
    renderHook(() => useSignInRenewal());
    fireEvent.keyDown(document.body);
    await pass(5 * MINUTE - 1);
    fireEvent.keyDown(document.body);
    expect(renewals()).toHaveLength(1);
    await pass(1);
    fireEvent.keyDown(document.body);
    expect(renewals()).toHaveLength(2);
  });

  // Scenario: Nobody at the page renews nothing
  it("sends nothing without activity", async () => {
    renderHook(() => useSignInRenewal());
    await pass(60 * MINUTE);
    expect(send).not.toHaveBeenCalled();
  });

  // Scenario: A failed renewal is tried again after a minute
  it.each([
    ["refused", () => Promise.resolve(new Response(null, { status: 401 }))],
    ["not sent", () => Promise.reject(new TypeError("offline"))],
  ])("tries again a minute after one that was %s", async (_name, answer) => {
    send.mockImplementationOnce(answer);
    renderHook(() => useSignInRenewal());
    fireEvent.keyDown(document.body);
    await pass(MINUTE - 1);
    fireEvent.keyDown(document.body);
    expect(renewals()).toHaveLength(1);
    await pass(1);
    fireEvent.keyDown(document.body);
    expect(renewals()).toHaveLength(2);
  });

  // Scenario: Leaving the dashboard stops the renewals
  it("stops with the page", () => {
    renderHook(() => useSignInRenewal()).unmount();
    fireEvent.keyDown(document.body);
    expect(send).not.toHaveBeenCalled();
  });
});

describe("a session that ends or is replaced", () => {
  // Scenario: Signing out drops a renewal under way
  // Scenario: A password change drops a renewal under way
  it.each([
    ["signing out", () => postLogout()],
    ["a password change", () => submitPasswordChange(VALUES)],
  ])("%s cancels the renewal and holds the next", async (_name, change) => {
    renderHook(() => useSignInRenewal());
    send.mockImplementationOnce(() => new Promise<Response>(() => undefined));
    fireEvent.keyDown(document.body);
    const [renewal] = renewals();
    expect(renewal?.signal?.aborted).toBe(false);

    const answer = Promise.withResolvers<Response>();
    send.mockReturnValueOnce(answer.promise);
    const changed = change();
    expect(renewal?.signal?.aborted).toBe(true);
    await pass(5 * MINUTE);
    fireEvent.keyDown(document.body);
    expect(renewals()).toHaveLength(1);

    answer.resolve(new Response(null, { status: 204 }));
    await changed;
    await pass(MINUTE);
    fireEvent.keyDown(document.body);
    expect(renewals()).toHaveLength(2);
  });
});
