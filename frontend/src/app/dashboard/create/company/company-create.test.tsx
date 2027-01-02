/**
 * Gherkin: tests/features/studio-per-deployment-ae0657.feature
 * Gherkin: tests/features/company-create-design-ae0805.feature
 */
import type { ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import CreateCarouselPage from "@/app/dashboard/create/page";
import { DeploymentProvider } from "@/components/providers";
import { API_ENDPOINTS } from "@/constants/api";
import { SLIDE_DESIGNS } from "@/constants/slide-designs";
import pt from "@/i18n/locales/pt.json";
import { ApiError } from "@/lib/api-client";
import type { BusinessProfile } from "@/schemas/business-profile";
import { INSURANCE_PROFILE } from "@/test/company-profile";
import { companyCreateRequest, initialCompanyForm } from "./company-form";

const m = vi.hoisted(() => ({
  apiCall: vi.fn<(url: string) => Promise<unknown>>(),
  create: vi.fn<(payload: unknown) => Promise<{ id: string }>>(),
  push: vi.fn<(href: string) => void>(),
}));

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: m.push }) }));
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall: (url: string) => m.apiCall(url),
}));
vi.mock("@/modules/editorial", () => ({
  useCreateCarousel: () => ({ mutateAsync: m.create, isPending: false }),
}));
vi.mock("@/modules/studio-team", () => ({
  AgentFace: () => null,
  AutopilotDefaultSwitch: () => <div>autopilot default</div>,
}));
vi.mock("@/app/dashboard/create/personal-create", () => ({
  PersonalCreate: () => <div>personal wizard</div>,
}));

const COPY = pt.companyCreate;

function renderPage(personal = false, company: string | null = null): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  const wrapper = ({
    children,
  }: Readonly<{ children: ReactNode }>): React.ReactElement => (
    <NextIntlClientProvider locale="pt" messages={pt}>
      <DeploymentProvider personal={personal} company={company}>
        <QueryClientProvider client={client}>{children}</QueryClientProvider>
      </DeploymentProvider>
    </NextIntlClientProvider>
  );
  render(<CreateCarouselPage />, { wrapper });
}

async function renderForm(
  patch: Partial<BusinessProfile> = {},
): Promise<HTMLElement> {
  m.apiCall.mockResolvedValue({ ...INSURANCE_PROFILE, ...patch });
  renderPage();
  return screen.findByRole("textbox", { name: COPY.topicLabel });
}

const submitButton = (): HTMLElement =>
  screen.getByRole("button", { name: COPY.submit });

beforeEach(() => {
  vi.resetAllMocks();
  m.create.mockResolvedValue({ id: "new-id" });
});

describe("the create screen of a company", () => {
  // Scenario: Insurance deployment
  it("offers only the profile's formats, with its default chosen", async () => {
    await renderForm();
    expect(m.apiCall).toHaveBeenCalledWith(API_ENDPOINTS.BUSINESS_PROFILE);
    const formats = within(
      screen.getByRole("group", { name: COPY.formatLabel }),
    ).getAllByRole("radio");
    expect(formats).toHaveLength(3);
    expect(screen.getByRole("radio", { name: /^Educativo/ })).toBeChecked();
    expect(
      screen.getByRole("radio", { name: /^Notícia do setor/ }),
    ).not.toBeChecked();
    expect(screen.queryByText("personal wizard")).not.toBeInTheDocument();
    expect(screen.getByText("autopilot default")).toBeVisible();
  });

  // Scenario: Insurance deployment
  it("shows the voice, sources, blocks, visual and publication", async () => {
    await renderForm();
    expect(screen.getByText(/^Seguros de Vida, como empresa/)).toBeVisible();
    expect(screen.getByText(/planalto\.gov\.br, susep\.gov\.br/)).toBeVisible();
    expect(screen.getByText(/Promessa de cobertura.*Clichês/)).toBeVisible();
    expect(screen.getByText(/Gabarito, Gochi Hand/)).toBeVisible();
    expect(screen.getByText(COPY.publicationOff)).toBeVisible();
  });

  // Scenario: A company that may not publish
  // Scenario: Where the work of an insurance company ends
  it.each([
    ["none", "publicationOwn"],
    ["life_insurance", "publicationChecked"],
  ] as const)(
    "tells a company with %s where its work ends",
    async (compliance, text) => {
      m.apiCall.mockResolvedValue({ ...INSURANCE_PROFILE, compliance });
      renderPage(false, "c-1");
      expect(await screen.findByText(COPY[text])).toBeVisible();
    },
  );

  it("describes a profile without rules, sources or a known template", async () => {
    await renderForm({
      compliance: "none",
      blocks_slop: false,
      citation_required: false,
      source_domains: [],
      template: "other",
      publication_enabled: true,
    });
    expect(screen.getByText(COPY.facts.noBlocks)).toBeVisible();
    expect(screen.getByText(COPY.facts.anySource)).toBeVisible();
    expect(screen.getByText("other")).toBeVisible();
    expect(screen.queryByText(COPY.publicationOff)).not.toBeInTheDocument();
  });

  // Scenario: A company's voice and look are fixed, and the form says so
  it("says that the persona and the style are the profile's", async () => {
    await renderForm();
    expect(screen.getByText(COPY.facts.fixedLabel)).toBeVisible();
    expect(screen.getByText(COPY.facts.fixed)).toBeVisible();
  });

  // Scenario: A company offers curiosities
  it("creates a curiosities carousel", async () => {
    const topic = await renderForm();
    await userEvent.type(topic, "Seguro no mundo");
    await userEvent.click(screen.getByRole("radio", { name: /^Curiosidades/ }));
    await userEvent.click(submitButton());
    await waitFor(() =>
      expect(m.create).toHaveBeenCalledWith(
        expect.objectContaining({ content_mode: "curiosities" }),
      ),
    );
  });

  // Scenario: The company's request names no persona
  it("creates the carousel and opens its workspace", async () => {
    const topic = await renderForm();
    expect(submitButton()).toBeDisabled();
    await userEvent.type(topic, "  Quem recebe?  ");
    await userEvent.click(
      screen.getByRole("radio", { name: /^Notícia do setor/ }),
    );
    await userEvent.click(submitButton());
    await waitFor(() =>
      expect(m.push).toHaveBeenCalledWith("/dashboard/create/new-id"),
    );
    expect(m.create).toHaveBeenCalledWith({
      topic: "Quem recebe?",
      audience: "Adultos com seguro de vida",
      niche: "Quem recebe?",
      theme: "auto",
      image_model: "openai",
      image_style: "flat_editorial",
      content_mode: "news_analysis",
    });
  });

  // Scenario: The usual design is chosen until another one is
  // Scenario: Each family shows a picture of its slides
  it("offers the usual design first and then every family", async () => {
    await renderForm();
    const group = screen.getByRole("group", { name: COPY.design.label });
    const designs = within(group).getAllByRole("radio");
    expect(designs).toHaveLength(SLIDE_DESIGNS.length);
    expect(designs[0]).toBeChecked();
    expect(designs[0]).toHaveAccessibleName(
      new RegExp(`^${COPY.design.usualName}`),
    );
    expect(group.querySelectorAll("img")).toHaveLength(
      SLIDE_DESIGNS.length - 1,
    );
    expect(within(group).getByText(COPY.design.hint)).toBeVisible();
  });

  // Scenario: The designs on a phone
  it("shows only the chosen design large on a phone", async () => {
    await renderForm();
    const small = "max-sm:sr-only";
    const wall = screen.getByRole("radio", { name: /^Parede de números/ });
    const words = within(wall.closest("label") as HTMLElement).getByText(
      pt.create.design.options.parede_de_numeros.desc,
    );
    expect(words).toHaveClass(small);
    wall.focus();
    await userEvent.keyboard(" ");
    expect(wall).toBeChecked();
    expect(words).not.toHaveClass(small);
  });

  // Scenario: The chosen family goes with the carousel
  // Scenario: Going back to the usual design
  // Scenario: The profile's look is said only where it is used
  it("sends the chosen family, and none after going back", async () => {
    const topic = await renderForm();
    await userEvent.type(topic, "Carência");
    await userEvent.click(
      screen.getByRole("radio", { name: /^Parede de números/ }),
    );
    expect(screen.queryByText(/Gabarito, Gochi Hand/)).not.toBeInTheDocument();
    await userEvent.click(submitButton());
    await waitFor(() =>
      expect(m.create).toHaveBeenCalledWith(
        expect.objectContaining({ visual_template: "parede_de_numeros" }),
      ),
    );
    await userEvent.click(
      screen.getByRole("radio", { name: new RegExp(COPY.design.usualName) }),
    );
    expect(screen.getByText(/Gabarito, Gochi Hand/)).toBeVisible();
    await userEvent.click(submitButton());
    await waitFor(() => expect(m.create).toHaveBeenCalledTimes(2));
    expect(m.create.mock.lastCall?.[0]).not.toHaveProperty("visual_template");
  });

  it("explains a refused request and clears it on the next change", async () => {
    m.create.mockRejectedValue(new ApiError(500, "boom"));
    const topic = await renderForm();
    await userEvent.type(topic, "Carência");
    await userEvent.click(submitButton());
    expect(await screen.findByRole("alert")).toHaveTextContent(
      pt.create.errors.createFailed,
    );
    await userEvent.type(topic, "!");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  // Scenario: No format the screen can create
  it("says when the profile has no format it can create", async () => {
    const topic = await renderForm({ modes: ["pov"], default_mode: "pov" });
    await userEvent.type(topic, "Carência");
    expect(screen.getByRole("alert")).toHaveTextContent(COPY.noFormat);
    expect(submitButton()).toBeDisabled();
  });

  it("needs an audience", async () => {
    const topic = await renderForm({ audience: null });
    await userEvent.type(topic, "Carência");
    expect(submitButton()).toBeDisabled();
  });

  // Scenario: Profile cannot be loaded
  it("explains a failed profile, keeps creation off and retries", async () => {
    m.apiCall.mockRejectedValueOnce(new Error("down"));
    m.apiCall.mockResolvedValueOnce(INSURANCE_PROFILE);
    renderPage();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      COPY.error.title,
    );
    expect(submitButton()).toBeDisabled();
    await userEvent.click(
      screen.getByRole("button", { name: COPY.error.retry }),
    );
    expect(
      await screen.findByRole("textbox", { name: COPY.topicLabel }),
    ).toBeVisible();
  });

  it("says the profile is loading", () => {
    m.apiCall.mockReturnValue(new Promise(() => undefined));
    renderPage();
    expect(screen.getByRole("status")).toHaveTextContent(
      pt.studioLoading.createForm,
    );
    expect(
      screen.queryByRole("button", { name: COPY.submit }),
    ).not.toBeInTheDocument();
  });

  it("shows the slide picked in the reference deck", async () => {
    await renderForm();
    await userEvent.click(
      screen.getByRole("button", { name: "Mostrar slide 5" }),
    );
    expect(screen.getByAltText("Slide 5: Não é herança")).toBeVisible();
    expect(screen.getByText("5 de 8")).toBeVisible();
  });

  it("shows no preview for a profile without a reference deck", async () => {
    await renderForm({ key: "other" });
    expect(screen.queryByText(COPY.preview.title)).not.toBeInTheDocument();
  });

  // Scenario: Personal deployment looks the same
  it("opens the personal wizard and asks for no profile", () => {
    renderPage(true);
    expect(screen.getByText("personal wizard")).toBeInTheDocument();
    expect(m.apiCall).not.toHaveBeenCalled();
  });
});

describe("company form defaults", () => {
  it("falls back to the first format it can create", () => {
    const form = initialCompanyForm({
      ...INSURANCE_PROFILE,
      modes: ["pov", "news_analysis"],
      default_mode: "pov",
    });
    expect(form.mode).toBe("news_analysis");
  });

  // Scenario: The company's request names no persona
  it("sends no persona or rubric field at all", () => {
    const request = companyCreateRequest(initialCompanyForm(INSURANCE_PROFILE));
    expect(request).not.toHaveProperty("persona_id");
    expect(request).not.toHaveProperty("rubric_id");
  });
});
