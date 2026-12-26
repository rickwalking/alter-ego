/**
 * Gherkin: tests/features/saved-covers-ae0688.feature and
 * tests/features/saved-covers-follow-ups-ae0702.feature
 */
import { NextIntlClientProvider } from "next-intl";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import en from "@/i18n/locales/en.json";
import { SavedCoverChoice } from "./saved-cover-choice";
import { SavedCoverOptions } from "./saved-cover-options";

const m = vi.hoisted(() => ({
  covers: [] as { asset_id: string; uses: number; created_at: string }[],
  hidden: new Set<string>(),
  list: vi.fn<() => Promise<unknown>>(),
  patch: vi.fn<(url: string, init: RequestInit) => Promise<void>>(),
}));

vi.unmock("next-intl");
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall: () => m.list(),
  apiCallNoContent: (url: string, init: RequestInit) => m.patch(url, init),
}));

const COPY = en.publish.savedCovers;

function saveCovers(count: number): void {
  m.covers = Array.from({ length: count }, (_, index) => ({
    asset_id: `c${index + 1}`,
    uses: index,
    created_at: "2026-10-01T00:00:00Z",
  }));
}

function renderCovers(covers: React.ReactElement): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  render(
    <NextIntlClientProvider locale="en" messages={en}>
      <QueryClientProvider client={client}>{covers}</QueryClientProvider>
    </NextIntlClientProvider>,
  );
}

function renderChoice(selectedId = ""): { onSelect: ReturnType<typeof vi.fn> } {
  const onSelect = vi.fn();
  renderCovers(
    <SavedCoverChoice selectedId={selectedId} onSelect={onSelect} />,
  );
  return { onSelect };
}

const coverRadios = (): Promise<HTMLElement[]> => screen.findAllByRole("radio");
const hideButton = (number: number): HTMLElement =>
  screen.getByRole("button", { name: `Hide saved cover ${number}` });

beforeEach(() => {
  vi.resetAllMocks();
  m.hidden.clear();
  saveCovers(3);
  m.list.mockImplementation(() =>
    Promise.resolve({
      items: m.covers.filter((cover) => !m.hidden.has(cover.asset_id)),
    }),
  );
  m.patch.mockImplementation((url, init) => {
    const id = url.split("/").at(-1) ?? "";
    const { hidden } = JSON.parse(init.body as string) as { hidden: boolean };
    m.hidden[hidden ? "add" : "delete"](id);
    return Promise.resolve();
  });
});

describe("the saved covers", () => {
  // Scenario: The least used covers come first, a page at a time
  it("shows twelve covers with their uses, then the next ones", async () => {
    saveCovers(14);
    renderChoice();
    const user = userEvent.setup();

    expect(await coverRadios()).toHaveLength(12);
    expect(
      screen.getByRole("radio", { name: "Saved cover 1: Not used yet" }),
    ).toBeVisible();
    expect(
      screen.getByRole("radio", { name: "Saved cover 2: In 1 carousel" }),
    ).toBeVisible();
    expect(
      screen.getByRole("radio", { name: "Saved cover 3: In 2 carousels" }),
    ).toBeVisible();

    await user.click(screen.getByRole("button", { name: "Show more (2)" }));
    expect(await coverRadios()).toHaveLength(14);
    expect(screen.queryByRole("button", { name: /Show more/ })).toBeNull();
  });

  // Scenario: Create a carousel with a saved cover
  it("chooses a cover and marks the chosen one", async () => {
    const { onSelect } = renderChoice("c1");
    const radios = await coverRadios();
    expect(radios[0]).toHaveAttribute("aria-checked", "true");
    expect(radios[1]).toHaveAttribute("aria-checked", "false");
    expect(radios[1]?.querySelector("img")?.getAttribute("src")).toContain(
      API_ENDPOINTS.SAVED_COVER_IMAGE("c2"),
    );

    await userEvent.setup().click(radios[1]!);
    expect(onSelect).toHaveBeenCalledExactlyOnceWith("c2");
  });

  // Scenario: Hide a cover and take it back
  it("hides the chosen cover, clears the choice and brings it back", async () => {
    const { onSelect } = renderChoice("c1");
    const user = userEvent.setup();
    await coverRadios();

    await user.click(hideButton(1));
    expect(await screen.findByText(new RegExp(COPY.hidden))).toBeVisible();
    await waitFor(() => expect(screen.getAllByRole("radio")).toHaveLength(2));
    expect(m.patch).toHaveBeenLastCalledWith(API_ENDPOINTS.SAVED_COVER("c1"), {
      method: HTTP_METHODS.PATCH,
      body: JSON.stringify({ hidden: true }),
    });
    expect(onSelect).toHaveBeenCalledExactlyOnceWith("");

    await user.click(screen.getByRole("button", { name: COPY.undo }));
    await waitFor(() => expect(screen.getAllByRole("radio")).toHaveLength(3));
    expect(screen.queryByText(new RegExp(COPY.hidden))).toBeNull();
  });

  // Scenario: Hide a cover and take it back
  it("keeps the choice when another cover is hidden", async () => {
    const { onSelect } = renderChoice("c1");
    await coverRadios();
    await userEvent.setup().click(hideButton(2));
    await waitFor(() => expect(screen.getAllByRole("radio")).toHaveLength(2));
    expect(onSelect).not.toHaveBeenCalled();
  });

  // Scenario: Hide a cover and take it back
  it("says so when the cover could not be hidden", async () => {
    renderChoice();
    await coverRadios();
    m.patch.mockRejectedValue(new Error("offline"));
    await userEvent.setup().click(hideButton(1));
    expect(await screen.findByRole("alert")).toHaveTextContent(COPY.hideFailed);
    expect(screen.getAllByRole("radio")).toHaveLength(3);
  });

  // Scenario: No saved covers yet
  it("says that covers will be kept here", async () => {
    saveCovers(0);
    renderChoice();
    expect(await screen.findByText(COPY.empty)).toBeVisible();
  });

  it("says so when the covers do not load", async () => {
    m.list.mockRejectedValue(new Error("offline"));
    renderChoice();
    expect(screen.getByRole("status")).toHaveTextContent(COPY.loading);
    expect(await screen.findByRole("alert")).toHaveTextContent(COPY.loadFailed);
  });

  // Scenario: The keyboard keeps its place after "Hide"
  it("moves the focus to Undo, then to the cover that came back", async () => {
    renderChoice();
    const user = userEvent.setup();
    await coverRadios();

    hideButton(2).focus();
    await user.keyboard("{Enter}");
    const undo = await screen.findByRole("button", { name: COPY.undo });
    await waitFor(() => expect(undo).toHaveFocus());

    await user.keyboard("{Enter}");
    await waitFor(() => expect(screen.getAllByRole("radio")).toHaveLength(3));
    await waitFor(() => expect(screen.getAllByRole("radio")[1]).toHaveFocus());
  });

  // Scenario: The keyboard keeps its place when "Hide" fails
  it("gives the focus back to the button that failed", async () => {
    renderChoice();
    const user = userEvent.setup();
    await coverRadios();
    m.patch.mockRejectedValue(new Error("offline"));
    hideButton(2).focus();
    await user.keyboard("{Enter}");
    await screen.findByRole("alert");
    await waitFor(() => expect(hideButton(2)).toHaveFocus());
  });

  // Scenario: The focus is not taken from another field
  it("leaves the focus where the owner moved it", async () => {
    renderChoice();
    const elsewhere = document.body.appendChild(
      document.createElement("input"),
    );
    await coverRadios();
    let answer: () => void = () => undefined;
    m.patch.mockImplementation(
      () => new Promise<void>((resolve) => (answer = resolve)),
    );
    await userEvent.setup().click(hideButton(1));
    await waitFor(() => expect(hideButton(1)).toBeDisabled());
    elsewhere.focus();
    answer();
    expect(await screen.findByText(new RegExp(COPY.hidden))).toBeVisible();
    expect(elsewhere).toHaveFocus();
    elsewhere.remove();
  });

  // Scenario: The arrow keys move between the covers
  it("moves the focus with the arrow keys without choosing", async () => {
    const { onSelect } = renderChoice("c2");
    const user = userEvent.setup();
    const radios = await coverRadios();
    const stops = (): number[] => radios.map((radio) => radio.tabIndex);
    expect(stops()).toEqual([-1, 0, -1]);

    radios[1]!.focus();
    await user.keyboard("{ArrowRight}");
    expect(radios[2]).toHaveFocus();
    expect(stops()).toEqual([-1, -1, 0]);
    await user.keyboard("{ArrowDown}");
    expect(radios[0]).toHaveFocus();
    await user.keyboard("{ArrowLeft}");
    expect(radios[2]).toHaveFocus();
    await user.keyboard("{ArrowUp}{a}");
    expect(radios[1]).toHaveFocus();
    expect(onSelect).not.toHaveBeenCalled();

    hideButton(3).focus();
    await user.keyboard("{ArrowRight}");
    expect(hideButton(3)).toHaveFocus();

    radios[0]!.focus();
    await user.keyboard("{Enter}");
    expect(onSelect).toHaveBeenCalledExactlyOnceWith("c1");
  });

  // Scenario: The arrow keys move between the covers
  it("lets Tab stop at the first cover when none is chosen", async () => {
    renderChoice();
    const radios = await coverRadios();
    expect(radios.map((radio) => radio.tabIndex)).toEqual([0, -1, -1]);
  });

  // Scenario: The last cover can be taken back
  it("keeps Undo on the publish step when the last cover is hidden", async () => {
    saveCovers(1);
    renderCovers(
      <SavedCoverOptions
        allowed={[{ asset_id: "c1", source: "saved" }]}
        currentAssetId={null}
        disabled={false}
        onChoose={vi.fn()}
      />,
    );
    const user = userEvent.setup();
    await coverRadios();
    await user.click(hideButton(1));
    const undo = await screen.findByRole("button", { name: COPY.undo });
    await waitFor(() => expect(screen.queryByRole("radio")).toBeNull());
    await user.click(undo);
    expect(await coverRadios()).toHaveLength(1);
  });
});
