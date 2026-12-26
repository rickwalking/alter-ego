import { describe, expect, it } from "vitest";
import { buildResumePayload, type ResumeContext } from "./resume-workflow";

/** Gherkin: tests/features/final-review-with-reason-ae0724.feature. */

const ctx = { deps: { lockVersion: 4 } } as ResumeContext;

describe("buildResumePayload", () => {
  /** Scenario: The reason is sent with the approval */
  it.each([
    [{ approvalReason: "Checked." }, { approval_reason: "Checked." }],
    [{ approvalReason: "" }, undefined],
    [undefined, undefined],
  ])("sends %j as %j", async (options, sent) => {
    const payload = await buildResumePayload(ctx, {
      action: "approve",
      options,
    });
    expect(payload).toEqual({
      action: "approve",
      expected_version: 4,
      ...(sent && { structured_feedback: sent }),
    });
  });
});
