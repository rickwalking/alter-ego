/** Gherkin: tests/features/dashboard-companies-ae0685.feature */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NextIntlClientProvider } from "next-intl";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { CompanySync } from "@/components/layout/company-sync";
import { DASHBOARD_SIDEBAR_SECTIONS } from "@/components/organisms/constants";
import { NeonSidebar } from "@/components/organisms/neon-sidebar";
import { DeploymentProvider, type Deployment } from "@/components/providers";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { usePublicationAllowed } from "@/modules/business-profile";
import { INSURANCE_PROFILE } from "@/test/company-profile";

const COMPANY = "seguros-teste";
const NAME = "Seguros (teste)";
const CREATED = "c-ana000000001";
const CHOICES = [
  { key: "pedro", display_name: "Pedro Marins" },
  { key: COMPANY, display_name: NAME },
];
const PERSONAL: Deployment = {
  personal: true,
  company: null,
  switchable: true,
  appearance: "light",
};
const CHOSEN: Deployment = {
  personal: false,
  company: COMPANY,
  switchable: true,
  appearance: "light",
};

const apiCall = vi.hoisted(() => vi.fn<(path: string) => Promise<unknown>>());
const session = vi.hoisted(() => ({ isAdmin: true }));
const assign = vi.fn();
const reload = vi.fn();

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({ usePathname: () => "/dashboard/create" }));
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall,
}));
vi.mock("@/modules/identity", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/modules/identity")>()),
  useAuth: () => ({
    user: null,
    isLoading: false,
    isAdmin: session.isAdmin,
    logout: vi.fn(),
  }),
}));

function show(
  deployment: Deployment,
  ui: React.ReactElement = (
    <NeonSidebar sections={DASHBOARD_SIDEBAR_SECTIONS} />
  ),
  locale: "pt" | "en" = "pt",
): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <NextIntlClientProvider
      locale={locale}
      messages={locale === "pt" ? pt : en}
    >
      <DeploymentProvider {...deployment}>
        <QueryClientProvider client={client}>{ui}</QueryClientProvider>
      </DeploymentProvider>
    </NextIntlClientProvider>,
  );
}

function clearChoice(): void {
  document.cookie = "studio_company=; path=/; max-age=0";
}

beforeEach(() => {
  session.isAdmin = true;
  apiCall.mockReset();
  apiCall.mockImplementation((path) =>
    Promise.resolve(
      path.endsWith("/choices")
        ? CHOICES
        : { ...INSURANCE_PROFILE, key: COMPANY, display_name: NAME },
    ),
  );
  assign.mockReset();
  reload.mockReset();
  vi.stubGlobal("location", { assign, reload });
  clearChoice();
});
afterEach(() => {
  clearChoice();
  vi.unstubAllGlobals();
});

describe("the company switcher", () => {
  // Scenario: Choosing a company
  it("stores the chosen company and loads its create screen", async () => {
    show(PERSONAL);
    await userEvent.click(
      await screen.findByRole("button", { name: /Empresa Pedro Marins/ }),
    );
    const own = screen.getByRole("button", { name: "Pedro Marins" });
    expect(own).toHaveAttribute("aria-current", "true");
    await userEvent.click(own);
    expect(assign).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: NAME }));
    expect(document.cookie).toContain(`studio_company=${COMPANY}`);
    expect(assign).toHaveBeenCalledWith("/dashboard/create");
  });

  // Scenario: Going back
  it("removes the choice and loads the personal dashboard", async () => {
    document.cookie = `studio_company=${COMPANY}; path=/`;
    show(CHOSEN);
    await userEvent.click(
      await screen.findByRole("button", { name: `Empresa ${NAME}` }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Pedro Marins" }));
    expect(document.cookie).not.toContain("studio_company");
    expect(assign).toHaveBeenCalledWith("/dashboard");
  });

  // Scenario: The keyboard
  it("opens, walks and closes with the keyboard, without loading anything", async () => {
    show(PERSONAL, undefined, "en");
    const trigger = await screen.findByRole("button", {
      name: /Company Pedro Marins/,
    });
    trigger.focus();
    await userEvent.keyboard("{Enter}");
    expect(trigger).toHaveAttribute("aria-expanded", "true");
    await userEvent.tab();
    await userEvent.tab();
    expect(screen.getByRole("button", { name: NAME })).toHaveFocus();
    await userEvent.keyboard("{Escape}");
    expect(trigger).toHaveFocus();
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("button", { name: NAME })).toBeNull();
    expect(assign).not.toHaveBeenCalled();
  });

  it("closes on a click outside", async () => {
    show(PERSONAL);
    const trigger = await screen.findByRole("button", { name: /Empresa/ });
    await userEvent.click(trigger);
    await userEvent.click(document.body);
    expect(trigger).toHaveAttribute("aria-expanded", "false");
  });

  // Scenario: The companies cannot be listed
  it("offers a retry when the companies cannot be listed", async () => {
    apiCall.mockRejectedValueOnce(new Error("down"));
    show(PERSONAL);
    await userEvent.click(screen.getByRole("button", { name: /Empresa/ }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Não foi possível carregar as empresas.",
    );
    expect(screen.queryByText("Carregando...")).toBeNull();
    expect(
      screen.getByRole("button", { name: "Empresa Não carregada" }),
    ).toBeVisible();
    await userEvent.click(
      screen.getByRole("button", { name: "Tentar de novo" }),
    );
    expect(await screen.findByRole("button", { name: NAME })).toBeVisible();
  });

  // Scenario: Only an administrator can choose
  // Scenario: No companies listed
  it.each([
    [false, true],
    [true, false],
  ])(
    "is not there for admin=%s on an installation with companies=%s",
    (isAdmin, switchable) => {
      session.isAdmin = isAdmin;
      show({ ...PERSONAL, switchable });
      expect(screen.queryByRole("button", { name: /Empresa/ })).toBeNull();
      expect(apiCall).not.toHaveBeenCalled();
    },
  );

  // Scenario: The pages of a company
  // Scenario: The way to the connection
  it("lists only the pages a company has", async () => {
    show(CHOSEN);
    const nav = within(await screen.findByRole("navigation"));
    const links = nav.getAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/dashboard/create",
      "/dashboard/workflow",
      "/dashboard/instagram",
      "/dashboard/rubrics",
      "/dashboard/knowledge",
    ]);
  });

  it("lists the settings of a company made in the studio", async () => {
    session.isAdmin = false;
    show({ ...CHOSEN, company: CREATED });
    const nav = within(await screen.findByRole("navigation"));
    expect(nav.getByRole("link", { name: "Seu estúdio" })).toHaveAttribute(
      "href",
      "/dashboard/studio",
    );
    expect(nav.getAllByRole("link")).toHaveLength(6);
  });
});

describe("a page made for another choice", () => {
  // Scenario: Another tab changed the company
  it("loads again when the choice changed", async () => {
    show(PERSONAL, <CompanySync />);
    expect(reload).not.toHaveBeenCalled();
    document.cookie = `studio_company=${COMPANY}; path=/`;
    window.dispatchEvent(new Event("focus"));
    await waitFor(() => expect(reload).toHaveBeenCalledTimes(1));
  });

  it("stays when the choice is the page's own", () => {
    document.cookie = `studio_company=${COMPANY}; path=/`;
    show(CHOSEN, <CompanySync />);
    expect(reload).not.toHaveBeenCalled();
  });

  // Scenario: No choice to follow
  it("never loads again for a company's own user", () => {
    session.isAdmin = false;
    show(CHOSEN, <CompanySync />);
    window.dispatchEvent(new Event("focus"));
    expect(reload).not.toHaveBeenCalled();
  });

  // Scenario: No companies listed
  it("ignores a leftover choice when no company is listed", () => {
    document.cookie = `studio_company=${COMPANY}; path=/`;
    show({ ...PERSONAL, switchable: false }, <CompanySync />);
    window.dispatchEvent(new Event("focus"));
    expect(reload).not.toHaveBeenCalled();
  });
});

function Publishing(): React.ReactElement {
  return <p>{usePublicationAllowed() ? "offered" : "off"}</p>;
}

describe("the screens of a served company", () => {
  // Scenario: Publishing for a listed company
  it("offers no publishing, whatever the profile says", () => {
    apiCall.mockResolvedValue({
      ...INSURANCE_PROFILE,
      publication_enabled: true,
    });
    show(CHOSEN, <Publishing />);
    expect(screen.getByText("off")).toBeVisible();
    expect(apiCall).not.toHaveBeenCalled();
  });
});
