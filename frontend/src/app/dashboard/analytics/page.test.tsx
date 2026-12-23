/** Gherkin: backend/tests/features/isolated_deployment_ae0664.feature */
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import AnalyticsPage from "./page";

vi.mock("./instagram-insights-section", () => ({
  InstagramInsightsSection: () => <p>instagram numbers</p>,
}));
vi.mock("@/modules/editorial-operations", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/modules/editorial-operations")>()),
  useEditorialAnalytics: () => ({
    data: {
      summary: {
        total_posts: 0,
        published_this_week: 0,
        published_this_month: 0,
        content_velocity_per_week: 0,
        status_breakdown: {},
        channels: [],
        pending_review: 0,
        draft_count: 0,
        quality_score_average: null,
        quality_score_count: 0,
      },
      velocity_by_week: [],
    },
    loading: false,
    error: null,
    disabled: false,
    refetch: vi.fn(),
  }),
}));

function renderPage(personal: boolean): void {
  render(
    <DeploymentProvider personal={personal}>
      <AnalyticsPage />
    </DeploymentProvider>,
  );
}

describe("the analytics page", () => {
  // Scenario: Personal features are off
  it("asks for no Instagram numbers on a company deployment", () => {
    renderPage(false);
    expect(screen.queryByText("instagram numbers")).not.toBeInTheDocument();
  });

  // Scenario: Personal deployment is unchanged
  it("keeps the Instagram numbers on the personal one", () => {
    renderPage(true);
    expect(screen.getByText("instagram numbers")).toBeVisible();
  });
});
