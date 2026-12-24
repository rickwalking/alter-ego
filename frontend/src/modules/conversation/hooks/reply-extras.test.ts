/** Gherkin: tests/features/chat-call-times-ae0686.feature */
import { describe, expect, it } from "vitest";
import type { Message } from "@/schemas/chat";
import { withCallTimes, withSources } from "./reply-extras";

const CALL_TIMES = {
  url: "https://cal.com/someone/intro?service=sprint",
  starts: ["2026-12-28T12:00:00.000Z"],
};

function message(role: Message["role"]): Message {
  return { id: role, role, content: "Hi", created_at: "2026-12-24T12:00:00Z" };
}

const TURN = [message("user"), message("assistant")];

describe("withCallTimes", () => {
  // Scenario: The times are shown under the answer
  it("adds the times to the reply and leaves the question alone", () => {
    expect(withCallTimes({ type: "call_times", ...CALL_TIMES })(TURN)).toEqual([
      TURN[0],
      { ...TURN[1], callTimes: CALL_TIMES },
    ]);
  });

  // Scenario: Times that cannot be trusted
  it.each([
    {},
    { ...CALL_TIMES, starts: [] },
    { ...CALL_TIMES, starts: ["tomorrow"] },
    { ...CALL_TIMES, starts: "2026-12-28T12:00:00.000Z" },
    { ...CALL_TIMES, url: "https://cal.com.example.org/x" },
    { ...CALL_TIMES, url: CALL_TIMES.url.replace("https:", "http:") },
    { ...CALL_TIMES, url: "javascript:alert(1)" },
    { ...CALL_TIMES, url: "/book" },
  ])("leaves out %j", (data) => {
    expect(withCallTimes(data)(TURN)).toBe(TURN);
  });

  it("changes nothing before the reply has started", () => {
    const question = [message("user")];
    expect(withCallTimes(CALL_TIMES)(question)).toBe(question);
    expect(withCallTimes(CALL_TIMES)([])).toEqual([]);
  });
});

describe("withSources", () => {
  it.each([
    [{ sources: ["a"], content: ["b"] }, ["a"]],
    [{ content: ["b"] }, ["b"]],
    [{}, []],
  ])("reads the sources of %j", (data, sources) => {
    expect(withSources(data)(TURN).at(-1)).toEqual({ ...TURN[1], sources });
  });
});
