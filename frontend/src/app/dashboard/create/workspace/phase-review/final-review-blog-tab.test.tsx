/** Gherkin: tests/features/studio-per-deployment-ae0657.feature */
import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import { FinalReviewBlogTab } from "./final-review-blog-tab";

const fetchPreview = vi.hoisted(() => vi.fn<() => Promise<Response>>());

vi.mock("@/lib/authenticated-fetch", () => ({
  authenticatedFetch: fetchPreview,
}));
vi.mock("@/modules/publishing", () => ({
  OpenBlogEditorButton: () => <button type="button">open editor</button>,
}));

async function renderTab(personal: boolean): Promise<void> {
  render(
    <DeploymentProvider personal={personal}>
      <FinalReviewBlogTab projectId="p" fallbackMarkdown="" copyUnsaved />
    </DeploymentProvider>,
  );
  await screen.findByText("# Draft");
}

beforeEach(() => {
  fetchPreview.mockResolvedValue(Response.json({ markdown: "# Draft" }));
});

describe("the blog tab of the final review", () => {
  // Scenario: Publication is off
  it("offers no blog editor on a company deployment", async () => {
    await renderTab(false);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  // Scenario: Personal deployment looks the same
  it("keeps the way to the editor on the personal one", async () => {
    await renderTab(true);
    expect(screen.getByRole("button", { name: "open editor" })).toBeVisible();
  });
});
