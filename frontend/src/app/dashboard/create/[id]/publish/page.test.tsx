/** Gherkin: tests/features/review-publish-page-ae0749.feature */
import { describe, expect, it, vi } from "vitest";
import OldPublishPage from "./page";

const redirect = vi.hoisted(() => vi.fn());
vi.mock("next/navigation", () => ({ redirect }));

describe("the old publish address", () => {
  // Scenario: The old addresses open the page
  it("leads to the review and publish page", async () => {
    await OldPublishPage({ params: Promise.resolve({ id: "p1" }) });
    expect(redirect).toHaveBeenCalledWith("/dashboard/create/p1?step=review");
  });
});
