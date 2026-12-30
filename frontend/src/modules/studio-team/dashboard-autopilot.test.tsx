/** Gherkin: tests/features/dashboard-autopilot-ae0708.feature */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import {
  AUTOPILOT_STATES,
  AUTOPILOT_STOP_REASONS,
  type CarouselAutopilot,
} from "@/schemas/autopilot";
import type { StudioAgent } from "@/schemas/studio-team";
import { AutopilotDefaultSwitch, StudioTeamCard } from "./index";

const api = vi.hoisted(() => ({
  call: vi.fn<(url: string, schema: unknown, init?: RequestInit) => unknown>(),
}));
vi.unmock("next-intl");
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall: api.call,
}));

const LOCALES = { en, pt };
const CAROUSEL_URL = API_ENDPOINTS.CAROUSEL_AUTOPILOT("c1");
const PILOT: StudioAgent = {
  role: "autopilot",
  name: "Rui",
  default_name: "Lohan",
  way_of_working: "",
  takes_instructions: false,
};
const OFF: CarouselAutopilot = {
  state: "off",
  reason: null,
  detail: "",
  phase: "outline",
  phase_status: "awaiting_human",
};
const behind = vi.fn<() => Promise<unknown>>();

/** An API whose carousel is at `shown` and that stores the choices sent. */
function serve(shown: CarouselAutopilot): void {
  api.call.mockReset();
  api.call.mockImplementation((url, _schema, init) => {
    if (url === API_ENDPOINTS.STUDIO_TEAM) return Promise.resolve([PILOT]);
    const sent = init
      ? (JSON.parse(init.body as string) as { is_on: boolean })
      : null;
    if (url === API_ENDPOINTS.STUDIO_AUTOPILOT_DEFAULT) {
      return Promise.resolve({ is_allowed: true, is_on: false, ...sent });
    }
    return Promise.resolve(
      sent ? { ...OFF, state: sent.is_on ? "on" : "off" } : shown,
    );
  });
}

function page(
  node: React.ReactElement,
  { locale = "en", client }: { locale?: "en" | "pt"; client: QueryClient },
): React.ReactElement {
  return (
    <NextIntlClientProvider locale={locale} messages={LOCALES[locale]}>
      <QueryClientProvider client={client}>
        <DeploymentProvider personal={false} company="mercado-aurora">
          {node}
        </DeploymentProvider>
      </QueryClientProvider>
    </NextIntlClientProvider>
  );
}

function newClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false } } });
}

const card = (phase = "outline"): React.ReactElement => (
  <StudioTeamCard
    carousel={{
      id: "c1",
      phase,
      phaseStatus: "awaiting_human",
      onBehind: behind,
    }}
  />
);

function sentTo(url: string): unknown[] {
  return api.call.mock.calls
    .filter(([to, , init]) => to === url && init?.method === HTTP_METHODS.PUT)
    .map(([, , init]) => JSON.parse(init?.body as string) as unknown);
}

const NAME = "Rui: Autopilot for this carousel";

describe("the autopilot of a carousel", () => {
  beforeEach(() => {
    behind.mockReset().mockResolvedValue(null);
    serve(OFF);
  });

  // Scenario: Turning the autopilot on for a carousel
  it("stores the choice and says the team goes on by itself", async () => {
    render(page(card(), { client: newClient() }));
    const pilot = await screen.findByRole("switch", { name: NAME });
    expect(pilot).not.toBeChecked();
    expect(pilot).toHaveAccessibleDescription(
      en.studioTeam.autopilot.states.off,
    );
    await userEvent.click(pilot);
    expect(
      await screen.findByText(en.studioTeam.autopilot.states.on),
    ).toBeVisible();
    expect(pilot).toBeChecked();
    expect(sentTo(CAROUSEL_URL)).toEqual([{ is_on: true }]);
  });

  // Scenario: Turning the autopilot off
  it("says the team waits after every step", async () => {
    serve({ ...OFF, state: "final_review" });
    render(page(card(), { client: newClient() }));
    const pilot = await screen.findByRole("switch", { name: NAME });
    expect(pilot).toBeChecked();
    await userEvent.click(pilot);
    await waitFor(() => expect(pilot).not.toBeChecked());
    expect(sentTo(CAROUSEL_URL)).toEqual([{ is_on: false }]);
  });

  // Scenario: The autopilot is turned on in another tab
  it("shows what was chosen elsewhere when the page is looked at", async () => {
    render(page(card(), { client: newClient() }));
    const pilot = await screen.findByRole("switch", { name: NAME });
    expect(pilot).not.toBeChecked();
    serve({ ...OFF, state: "on" });
    window.dispatchEvent(new Event("visibilitychange"));
    await waitFor(() => expect(pilot).toBeChecked());
  });

  // Scenario: The autopilot stopped
  it.each<["en" | "pt", Pick<CarouselAutopilot, "reason" | "detail">, RegExp]>([
    ["en", { reason: "voice_score", detail: "55" }, /your voice: 55 of 100/],
    ["pt", { reason: "voice_score", detail: "55" }, /sua voz: 55 de 100/],
    ["en", { reason: "quality", detail: "4" }, /found something in slide 4\./],
    [
      "en",
      { reason: "quality", detail: "" },
      /found something in the slides\./,
    ],
    ["pt", { reason: "quality", detail: "" }, /encontrou algo nos slides\./],
    ["pt", { reason: "blocked_phrase", detail: "garantido" }, /: garantido\./],
  ])("says why in %s: %o", async (locale, stop, text) => {
    serve({ ...OFF, state: "stopped", ...stop });
    render(page(card(), { locale, client: newClient() }));
    expect(await screen.findByText(text)).toBeVisible();
    expect(screen.getByRole("switch")).toBeChecked();
  });

  // Scenario: The autopilot stopped
  it("has words for every state and reason in both languages", () => {
    for (const { studioTeam } of [en, pt]) {
      const { states, reasons } = studioTeam.autopilot;
      expect(Object.keys(states)).toEqual([...AUTOPILOT_STATES]);
      expect(Object.keys(reasons)).toEqual([...AUTOPILOT_STOP_REASONS]);
    }
  });

  // Scenario: The autopilot has nothing to do here
  it.each(["finished", "owner"] as const)(
    "shows no switch when it is %s",
    async (state) => {
      serve({ ...OFF, state });
      render(page(card(), { client: newClient() }));
      expect(
        await screen.findByText(en.studioTeam.autopilot.states[state]),
      ).toBeVisible();
      expect(screen.queryByRole("switch")).toBeNull();
    },
  );

  // Scenario: The state follows the steps
  it("reads the state again at the next step and keeps the card", async () => {
    const client = newClient();
    const { rerender } = render(page(card("outline"), { client }));
    const pilot = await screen.findByRole("switch");
    serve({ ...OFF, state: "stopped", reason: "outline", phase: "content" });
    rerender(page(card("content"), { client }));
    expect(pilot).toBeInTheDocument();
    expect(
      await screen.findByText(en.studioTeam.autopilot.reasons.outline),
    ).toBeVisible();
    expect(behind).not.toHaveBeenCalled();
  });

  // Scenario: The page is behind the autopilot
  it("asks for the workflow once per answer while the page is behind", async () => {
    serve({ ...OFF, state: "final_review", phase: "final_review" });
    render(page(card("images"), { client: newClient() }));
    await screen.findByText(en.studioTeam.autopilot.states.final_review);
    await waitFor(() => expect(behind).toHaveBeenCalledOnce());
  });

  // Scenario: A choice that is not stored
  it("stays as it was when the choice is refused", async () => {
    render(page(card(), { client: newClient() }));
    const pilot = await screen.findByRole("switch");
    api.call.mockRejectedValueOnce(new Error("refused"));
    await userEvent.click(pilot);
    expect(await screen.findByText("Not changed. Try again.")).toBeVisible();
    expect(pilot).not.toBeChecked();
  });

  // Scenario: A choice that is not stored
  it("says so when the state cannot be read", async () => {
    api.call.mockImplementation((url) =>
      url === API_ENDPOINTS.STUDIO_TEAM
        ? Promise.resolve([PILOT])
        : Promise.reject(new Error("down")),
    );
    render(page(card(), { client: newClient() }));
    expect(
      await screen.findByText("The autopilot could not be loaded."),
    ).toBeVisible();
  });
});

describe("the autopilot of new carousels", () => {
  beforeEach(() => serve(OFF));

  // Scenario: The choice for new carousels
  it("stores the choice and names the studio's autopilot", async () => {
    render(
      page(<AutopilotDefaultSwitch />, { locale: "pt", client: newClient() }),
    );
    const pilot = await screen.findByRole("switch", {
      name: "Piloto automático nos novos carrosséis",
    });
    expect(await screen.findByText("Rui, piloto automático")).toBeVisible();
    expect(pilot).not.toBeChecked();
    await userEvent.click(pilot);
    await waitFor(() => expect(pilot).toBeChecked());
    expect(sentTo(API_ENDPOINTS.STUDIO_AUTOPILOT_DEFAULT)).toEqual([
      { is_on: true },
    ]);
  });

  // Scenario: A choice that is not stored
  it("says so when the default is refused", async () => {
    render(page(<AutopilotDefaultSwitch />, { client: newClient() }));
    const pilot = await screen.findByRole("switch");
    api.call.mockRejectedValueOnce(new Error("refused"));
    await userEvent.click(pilot);
    expect(await screen.findByText("Not changed. Try again.")).toBeVisible();
    expect(pilot).not.toBeChecked();
  });
});
