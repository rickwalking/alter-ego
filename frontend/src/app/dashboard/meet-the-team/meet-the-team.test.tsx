/** Gherkin: tests/features/meet-the-team-ae0797.feature */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NextIntlClientProvider } from "next-intl";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import { API_ENDPOINTS } from "@/constants/api";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { REDUCED_MOTION_QUERY } from "@/lib/use-media-query";
import { STUDIO_ROLE_VALUES, type StudioAgent } from "@/schemas/studio-team";
import { MeetTheTeam } from "./meet-the-team";

const m = vi.hoisted(() => ({
  apiCall:
    vi.fn<(url: string, schema: unknown, init?: RequestInit) => unknown>(),
}));

vi.unmock("next-intl");
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall: m.apiCall,
}));

const DEFAULTS = ["Zaya", "Tomás", "Lia", "Davi", "Lauren", "Lohan"];
const RENAMED = ["Iara", "Beto", "Rosa", "Caio", "Dona Alzira", "Zeca"];
const COPY = pt.meetTheTeam;
const LOCALES = { pt, en };
const NEVER = new Promise<never>(() => undefined);

function team(names: readonly string[]): StudioAgent[] {
  return STUDIO_ROLE_VALUES.map((role, at) => ({
    role,
    name: names[at] ?? "",
    default_name: DEFAULTS[at] ?? "",
    way_of_working: "",
    takes_instructions: role !== "autopilot",
  }));
}

/** An API with the team `names`, which stores the name it is sent. */
function serve(names: readonly string[]): void {
  m.apiCall.mockImplementation((url, _schema, init) => {
    if (url === API_ENDPOINTS.STUDIO_TEAM) return Promise.resolve(team(names));
    const agent = team(names).find(({ role }) => url.endsWith(`/${role}`));
    const sent = JSON.parse(init?.body as string) as Partial<StudioAgent>;
    return Promise.resolve({ ...agent, ...sent });
  });
}

function show({
  locale = "pt",
  company = null as string | null,
}: { locale?: "pt" | "en"; company?: string | null } = {}): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <NextIntlClientProvider locale={locale} messages={LOCALES[locale]}>
      <QueryClientProvider client={client}>
        <DeploymentProvider personal={company === null} company={company}>
          <MeetTheTeam />
        </DeploymentProvider>
      </QueryClientProvider>
    </NextIntlClientProvider>,
  );
}

function headings(level: number): (string | null)[] {
  return screen
    .getAllByRole("heading", { level })
    .map((heading) => heading.textContent);
}

function portraits(): string[] {
  return [...document.querySelectorAll("img")].map(
    (image) => new URL(image.src).pathname,
  );
}

describe("the page that introduces the team", () => {
  const scrollIntoView = vi.fn<Element["scrollIntoView"]>();

  beforeEach(() => {
    scrollIntoView.mockReset();
    Element.prototype.scrollIntoView = scrollIntoView;
    m.apiCall.mockReset();
    serve(DEFAULTS);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    Reflect.deleteProperty(Element.prototype, "scrollIntoView");
  });

  // Scenario: The agents are introduced in the order of the work
  it("introduces the six agents under the steps of the create page", async () => {
    show();
    await screen.findByText("Zaya");
    const roles = STUDIO_ROLE_VALUES.map((role) => COPY.agents[role].role);
    expect(headings(3)).toEqual(
      DEFAULTS.map((name, at) => `${name} ${roles[at] ?? ""}`),
    );
    const { brief, research, outline, slides, review } = pt.create.steps;
    expect(headings(2)).toEqual([
      brief,
      research,
      outline,
      slides,
      review,
      COPY.autopilotTitle,
      COPY.end.title,
    ]);
    expect(portraits()).toEqual(
      STUDIO_ROLE_VALUES.map((role) => `/studio-team/${role}.webp`),
    );
    for (const role of STUDIO_ROLE_VALUES) {
      expect(screen.getByText(COPY.agents[role].text)).toBeVisible();
      expect(screen.getByText(COPY.agents[role].you)).toBeVisible();
    }
    expect(screen.getAllByText(`${COPY.yourTurn}:`)).toHaveLength(7);
  });

  // Scenario: The agents are introduced in the order of the work
  it("shows that the autopilot waits at the last step only", () => {
    show();
    const track = screen.getByRole("figure", { name: COPY.example.trackTitle });
    const steps = within(track)
      .getAllByRole("listitem")
      .map((step) => step.textContent);
    expect(steps).toHaveLength(4);
    expect(steps.slice(0, 3).join()).not.toContain(COPY.example.waits);
    expect(steps[3]).toBe(`${pt.create.steps.review}${COPY.example.waits}`);
  });

  // Scenario: The names are those the studio chose
  it("shows the names of a made-up company and none of the default ones", async () => {
    serve(RENAMED);
    show({ company: "mercado-aurora" });
    for (const name of RENAMED) {
      expect(await screen.findByText(name)).toBeVisible();
    }
    for (const name of DEFAULTS) {
      expect(document.body).not.toHaveTextContent(name);
    }
  });

  // Scenario: The page is told in Portuguese and in English
  it.each(["pt", "en"] as const)("is told in %s", (locale) => {
    show({ locale });
    const { lead, agents } = LOCALES[locale].meetTheTeam;
    expect(screen.getByText(lead)).toBeVisible();
    expect(screen.getByText(agents.story.text)).toBeVisible();
    expect(JSON.stringify(LOCALES[locale].meetTheTeam)).not.toMatch(/[—–]/);
    expect(agents.design.you).toContain(
      LOCALES[locale].slideEditor.pictures.start,
    );
  });

  // Scenario: What happens after the approval depends on the studio
  it("speaks of files only where nothing is published", () => {
    show({ company: "mercado-aurora" });
    expect(screen.getByText(COPY.agents.review.youFiles)).toBeVisible();
    expect(screen.queryByText(COPY.agents.review.you)).toBeNull();
    expect(headings(2)).toContain(pt.create.steps.reviewFiles);
  });

  // Scenario: The names are still loading
  it("can be read before the names are there", () => {
    m.apiCall.mockReturnValue(NEVER);
    show();
    expect(screen.getByRole("status")).toHaveTextContent(pt.studioLoading.team);
    expect(screen.getByText(COPY.agents.research.text)).toBeVisible();
    expect(headings(3)[0]).toBe(COPY.agents.research.role);
  });

  // Scenario: The team cannot be read
  it("introduces the agents by their role and tries again", async () => {
    m.apiCall.mockRejectedValue(new Error("down"));
    show();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      pt.loadProblem.team,
    );
    expect(headings(3)).toEqual(
      STUDIO_ROLE_VALUES.map((role) => COPY.agents[role].role),
    );
    serve(DEFAULTS);
    await userEvent.click(
      screen.getByRole("button", { name: pt.loadProblem.retry }),
    );
    expect(await screen.findByText("Zaya")).toBeVisible();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  // Scenario: A picture that cannot be loaded
  it("puts the first letter in the place of a missing picture", async () => {
    serve(RENAMED);
    show();
    await screen.findByText("Iara");
    const [first] = document.querySelectorAll("img");
    fireEvent.error(first!);
    expect(screen.getByText("I")).toBeInTheDocument();
    expect(portraits()).toHaveLength(5);
  });

  // Scenario: The end leads on
  it("leads to the create page and renames an agent in place", async () => {
    show();
    await screen.findByText("Lia");
    expect(screen.getByRole("link", { name: COPY.end.create })).toHaveAttribute(
      "href",
      "/dashboard/create",
    );
    const rename = screen.getByRole("button", { name: COPY.end.rename });
    expect(rename).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(rename);
    expect(rename).toHaveAttribute("aria-expanded", "true");
    const writer = await screen.findByRole("textbox", {
      name: "Nome para Texto",
    });
    await userEvent.clear(writer);
    await userEvent.type(writer, "Bia");
    await userEvent.click(
      screen.getByRole("button", { name: pt.studioTeam.save }),
    );
    expect(
      await screen.findByRole("heading", { level: 3, name: /^Bia/ }),
    ).toBeVisible();
    await userEvent.click(rename);
    expect(screen.queryByRole("textbox")).toBeNull();
  });

  // Scenario: The names open where the person can see them
  it.each([
    { reduced: false, behavior: "smooth" },
    { reduced: true, behavior: "auto" },
  ])(
    "shows the opened names and gives them the focus (reduced motion: $reduced)",
    async ({ reduced, behavior }) => {
      vi.stubGlobal("matchMedia", (query: string) => ({
        matches: reduced && query === REDUCED_MOTION_QUERY,
      }));
      show();
      const rename = screen.getByRole("button", { name: COPY.end.rename });
      expect(scrollIntoView).not.toHaveBeenCalled();
      await userEvent.click(rename);
      const card = screen.getByRole("group", { name: COPY.end.rename });
      expect(rename).toHaveAttribute("aria-controls", card.id);
      expect(card).toBeVisible();
      expect(card).toHaveFocus();
      expect(scrollIntoView.mock.contexts).toEqual([card]);
      expect(scrollIntoView).toHaveBeenCalledWith({ behavior, block: "start" });
      await userEvent.click(rename);
      expect(card).not.toBeVisible();
      expect(rename).toHaveFocus();
      expect(scrollIntoView).toHaveBeenCalledTimes(1);
    },
  );
});
