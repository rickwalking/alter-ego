/** Gherkin: tests/features/studio-per-deployment-ae0657.feature */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import LoginPage from "@/app/login/page";
import { NeonSidebar } from "@/components/organisms/neon-sidebar";
import { DASHBOARD_SIDEBAR_SECTIONS } from "@/components/organisms/constants";
import { DeploymentProvider } from "@/components/providers";
import { companyMessages } from "@/i18n/company-messages";
import company from "@/i18n/locales/company/pt.json";
import pt from "@/i18n/locales/pt.json";
import { INSURANCE_PROFILE } from "@/test/company-profile";

const PERSONAL = /pedro|marins|alter.?ego|neon/i;
const apiCall = vi.hoisted(() => vi.fn<() => Promise<unknown>>());

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard/create",
  useRouter: () => ({ push: vi.fn(), refresh: vi.fn() }),
}));
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall,
}));
vi.mock("@/modules/identity", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/modules/identity")>()),
  useAuth: () => ({
    user: {
      id: "u",
      email: "ana@example.com",
      full_name: "ana",
      role: "admin",
    },
    isLoading: false,
    isAdmin: true,
    logout: vi.fn(),
  }),
}));

function renderFor(personal: boolean, page: React.ReactElement): HTMLElement {
  const messages = personal ? pt : companyMessages(pt, company);
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <NextIntlClientProvider locale="pt" messages={messages}>
      <DeploymentProvider personal={personal}>
        <QueryClientProvider client={client}>{page}</QueryClientProvider>
      </DeploymentProvider>
    </NextIntlClientProvider>,
  ).container;
}

const SIDEBAR = (
  <NeonSidebar sections={DASHBOARD_SIDEBAR_SECTIONS} showUserFooter />
);

beforeEach(() => {
  apiCall.mockReset().mockResolvedValue(INSURANCE_PROFILE);
});

describe("the shell of a company deployment", () => {
  // Scenario: A company deployment shows no personal identity
  it("names the company and shows no personal name or photo", async () => {
    const shell = renderFor(false, SIDEBAR);
    expect(await screen.findByText("Seguros de Vida")).toBeVisible();
    expect(shell.innerHTML).not.toMatch(PERSONAL);
    expect(screen.getByText("A")).toBeVisible();
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });

  // Scenario: The personal site is off on a company deployment
  it("links to no chat, blog or calendar", () => {
    renderFor(false, SIDEBAR);
    const links = screen
      .getAllByRole("link")
      .map((link) => link.getAttribute("href"));
    expect(links).toContain("/dashboard/create");
    expect(links).not.toContain("/dashboard/chat");
    expect(links).not.toContain("/dashboard/blog-posts");
    expect(links).not.toContain("/dashboard/calendar");
  });

  it("falls back to a neutral name when the profile cannot be read", async () => {
    apiCall.mockRejectedValue(new Error("down"));
    renderFor(false, SIDEBAR);
    expect(await screen.findByText("Estúdio")).toBeVisible();
  });

  // Scenario: A company deployment shows no personal identity
  it("has a login page without a person or a link to a site", () => {
    const login = renderFor(false, <LoginPage />);
    expect(screen.getByRole("banner")).toHaveTextContent("Estúdio");
    expect(login.textContent).not.toMatch(PERSONAL);
    expect(screen.queryByRole("contentinfo")).not.toBeInTheDocument();
  });
});

describe("the shell of the personal deployment", () => {
  // Scenario: Personal deployment looks the same
  it("keeps its brand, photo, chat and blog, and loads no profile", () => {
    renderFor(true, SIDEBAR);
    expect(screen.getByText("Alter Ego")).toBeVisible();
    expect(screen.getByAltText("Pedro")).toBeVisible();
    expect(
      screen.getAllByRole("link").map((l) => l.getAttribute("href")),
    ).toEqual(
      expect.arrayContaining(["/dashboard/chat", "/dashboard/blog-posts"]),
    );
    expect(apiCall).not.toHaveBeenCalled();
  });

  // Scenario: Personal deployment looks the same
  it("keeps its login page", () => {
    renderFor(true, <LoginPage />);
    expect(screen.getByRole("banner")).toHaveTextContent("Pedro Marins");
    expect(screen.getByText("Authentication")).toBeVisible();
    expect(screen.getByRole("contentinfo")).toHaveTextContent("Pedro Marins");
  });
});
