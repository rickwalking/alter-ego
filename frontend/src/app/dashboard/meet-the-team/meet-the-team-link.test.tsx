/** Gherkin: tests/features/meet-the-team-ae0797.feature */
import { describe, expect, it, vi } from "vitest";
import { CompanyCreate } from "@/app/dashboard/create/company/company-create";
import { DashboardHome } from "@/app/dashboard/dashboard-home";
import { DeploymentProvider } from "@/components/providers";
import en from "@/i18n/locales/en.json";
import { render, screen } from "@/test/utils";
import MeetTheTeamPage, { generateMetadata } from "./page";

vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall: () => new Promise<never>(() => undefined),
}));
vi.mock("@/lib/page-metadata", () => ({
  pageMetadata: (key: string) => Promise.resolve({ title: key }),
}));
vi.mock("@/modules/editorial-operations", () => ({
  useEditorialAnalytics: () => ({}),
}));
vi.mock("@/app/dashboard/dashboard-analytics", () => ({
  DashboardAnalyticsStats: () => null,
  DashboardAnalyticsActivity: () => null,
}));

const PAGE = "/dashboard/meet-the-team";

function show(node: React.ReactElement, company: string | null): void {
  render(
    <DeploymentProvider personal={false} company={company}>
      {node}
    </DeploymentProvider>,
  );
}

function wayIn(): HTMLElement | null {
  return screen.queryByRole("link", { name: en.meetTheTeam.link });
}

describe("the way to the page about the team", () => {
  // Scenario: The way in from the main page
  it("stands on the main page", () => {
    show(<DashboardHome />, null);
    expect(wayIn()).toHaveAttribute("href", PAGE);
  });

  // Scenario: A studio without a main page
  it("stands on the create page of a company without a main page", () => {
    show(<CompanyCreate />, "mercado-aurora");
    expect(wayIn()).toHaveAttribute("href", PAGE);
  });

  // Scenario: A studio without a main page
  it("is not repeated where the company has a main page", () => {
    show(<CompanyCreate />, null);
    expect(wayIn()).toBeNull();
  });

  // Scenario: The way in from the main page
  it("leads to a page with its own title", async () => {
    show(<MeetTheTeamPage />, null);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      en.meetTheTeam.title,
    );
    expect(await generateMetadata()).toEqual({ title: "meetTheTeam" });
  });
});
