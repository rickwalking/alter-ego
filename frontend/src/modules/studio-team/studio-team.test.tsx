/** Gherkin: tests/features/studio-team-ae0707.feature */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { CreateProgressSteps } from "@/app/dashboard/create/create-progress-steps";
import { CREATE_STEP_IDS } from "@/app/dashboard/create/step-ids";
import { DeploymentProvider } from "@/components/providers";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { STUDIO_ROLE_VALUES, type StudioAgent } from "@/schemas/studio-team";
import { StudioTeamCard } from "./index";

const api = vi.hoisted(() => ({
  call: vi.fn<(url: string, schema: unknown, init?: RequestInit) => unknown>(),
}));
vi.mock("@/lib/api-client", () => ({ apiCall: api.call }));

const NAMES = ["Zaya", "Tomás", "Lia", "Davi", "Lauren", "Lohan"];

function team(writer = "Lia"): StudioAgent[] {
  return STUDIO_ROLE_VALUES.map((role, at) => ({
    role,
    name: role === "writing" ? writer : (NAMES[at] ?? ""),
    default_name: NAMES[at] ?? "",
    way_of_working: "",
    takes_instructions: role !== "autopilot",
  }));
}

/** An API that lists `listed` and stores what it is sent. */
function serve(listed: StudioAgent[]): void {
  api.call.mockImplementation((url, _schema, init) => {
    if (url === API_ENDPOINTS.STUDIO_TEAM) return Promise.resolve(listed);
    const sent = JSON.parse(init?.body as string) as Partial<StudioAgent>;
    const agent = listed.find((one) => url.endsWith(`/${one.role}`));
    return Promise.resolve({ ...agent, ...sent });
  });
}

function show(node: React.ReactElement, client = new QueryClient()): void {
  client.setDefaultOptions({ queries: { retry: false } });
  render(
    <QueryClientProvider client={client}>
      <DeploymentProvider personal={false} company="mercado-aurora">
        {node}
        <StudioTeamCard />
      </DeploymentProvider>
    </QueryClientProvider>,
  );
}

const steps = (
  <CreateProgressSteps
    activeStepId={CREATE_STEP_IDS.BRIEF}
    onStepChange={() => undefined}
  />
);
const writer = (): Promise<HTMLElement> =>
  screen.findByRole("textbox", { name: "Name for Writing" });
const saveButton = (): HTMLElement =>
  screen.getByRole("button", { name: "Save" });

/** The change sent for the writer, or undefined. */
function sent(): unknown {
  const call = api.call.mock.calls.find(
    ([url]) => url === API_ENDPOINTS.STUDIO_TEAM_ROLE("writing"),
  );
  expect(call?.[2]?.method).toBe(HTTP_METHODS.PUT);
  return JSON.parse(call?.[2]?.body as string);
}

describe("the studio team", () => {
  beforeEach(() => serve(team()));

  // Scenario: The team is listed on the carousel page
  it("lists six members, the autopilot by name only", async () => {
    show(<span />);
    await writer();
    const names = screen
      .getAllByRole("textbox", { name: /^Name for/ })
      .map((input) => (input as HTMLInputElement).value);
    expect(names).toEqual(NAMES);
    expect(
      screen.getAllByRole("button", { name: /should work$/ }),
    ).toHaveLength(5);
    expect(
      screen.queryByRole("button", { name: "How Lohan should work" }),
    ).toBeNull();
    expect(screen.queryByRole("switch")).toBeNull();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  // Scenario: The steps carry the names
  it("names who does each step", async () => {
    serve(team("Bia"));
    show(steps);
    const content = screen.getByRole("tab", { name: /Slides/ });
    await waitFor(() => expect(content).toHaveTextContent("Bia"));
    const brief = screen.getByRole("tab", { name: /Brief/ });
    expect(brief).toHaveTextContent(/^1Brief$/);
    expect(screen.getByRole("tab", { name: /Outline/ })).toHaveTextContent(
      "Tomás",
    );
    expect(screen.getByRole("tab", { name: /Review/ })).toHaveTextContent(
      /^5Review and download.*Lauren$/,
    );
  });

  // Scenario: Renaming a member
  it("stores a new name and shows it in the steps", async () => {
    show(steps);
    const input = await writer();
    await userEvent.clear(input);
    await userEvent.type(input, " Bia ");
    await userEvent.click(saveButton());
    expect(await screen.findByText("Saved")).toBeInTheDocument();
    expect(sent()).toEqual({ name: "Bia", way_of_working: "" });
    expect(input).toHaveValue("Bia");
    expect(screen.getByRole("tab", { name: /Slides/ })).toHaveTextContent(
      "Bia",
    );
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  // Scenario: Renaming a member
  it("goes back to the default name when the name is emptied", async () => {
    serve(team("Bia"));
    show(<span />);
    await userEvent.clear(await writer());
    await userEvent.click(saveButton());
    await screen.findByText("Saved");
    expect(sent()).toEqual({ name: "Lia", way_of_working: "" });
  });

  // Scenario: Telling a member how to work
  it("stores how a member should work", async () => {
    show(<span />);
    const row = (await writer()).closest("li") as HTMLElement;
    const toggle = within(row).getByRole("button", {
      name: "How Lia should work",
    });
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(toggle);
    const text = within(row).getByRole("textbox", {
      name: "How Lia should work",
    });
    expect(text).toHaveAttribute("maxlength", "500");
    await userEvent.type(text, "Short.");
    expect(within(row).getByText("6 of 500")).toBeInTheDocument();
    await userEvent.click(saveButton());
    await screen.findByText("Saved");
    expect(sent()).toEqual({ name: "Lia", way_of_working: "Short." });
  });

  // Scenario: Telling a member how to work
  it("opens a member that was already told how to work", async () => {
    const told = team().map((agent) => ({ ...agent, way_of_working: "Plain" }));
    serve(told.slice(0, 1));
    show(<span />);
    expect(await screen.findByDisplayValue("Plain")).toBeVisible();
  });

  // Scenario: A change that is not stored
  it("keeps what was typed when the change is refused", async () => {
    show(<span />);
    const input = await writer();
    await userEvent.type(input, "na");
    api.call.mockRejectedValueOnce(new Error("refused"));
    await userEvent.click(saveButton());
    expect(await screen.findByText("Not saved. Try again.")).toBeVisible();
    expect(input).toHaveValue("Liana");
    expect(saveButton()).toBeEnabled();
  });

  // Scenario: The team cannot be read
  it("shows the steps without names when the team does not load", async () => {
    api.call.mockRejectedValue(new Error("down"));
    show(steps);
    expect(
      await screen.findByText("The team could not be loaded."),
    ).toBeVisible();
    expect(screen.getByRole("tab", { name: /Slides/ })).toHaveTextContent(
      /^4Slides$/,
    );
  });
});
