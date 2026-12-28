import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { approvedState, routes, showPage } from "./review-page.test-utils";

/** Gherkin: tests/features/review-without-files-ae0751.feature */

const MAKE_ROUTE = "POST /api/carousels/p1/republish";
const MADE = {
  project_id: "p1",
  status: "republished",
  artifact_version: "v2",
};

const approval = (): HTMLElement =>
  screen.getByRole("button", { name: "Approve carousel" });
const makeFiles = (): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name: "Make the files" }));

describe("the review of a carousel without its files", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  // Scenario: The files were not made
  it("makes the files, then opens the approval", async () => {
    const { sent } = showPage({
      project: { files: "missing" },
      reread: { files: "ready" },
      answers: { [MAKE_ROUTE]: { body: MADE } },
    });
    expect(screen.getByText("The files were not made")).toBeVisible();
    expect(
      screen.getByText("The approval opens when the files are ready."),
    ).toBeVisible();
    expect(approval()).toBeDisabled();

    await makeFiles();

    await waitFor(() => expect(approval()).toBeEnabled());
    expect(routes(sent)).toEqual([MAKE_ROUTE]);
    expect(screen.queryByText("The files were not made")).toBeNull();
  });

  // Scenario: Making the files fails again
  it.each([
    [422, /could not be made/],
    [409, /being made already/],
  ])("says why nothing was made after a %i", async (status, told) => {
    showPage({
      project: { files: "missing" },
      answers: { [MAKE_ROUTE]: { status, body: { detail: "x" } } },
    });
    await makeFiles();
    expect(await screen.findByText(told)).toBeVisible();
    expect(approval()).toBeDisabled();
  });

  // Scenario: The files are being made
  it.each(["making", undefined] as const)(
    "waits for files that are %s",
    async (files) => {
      vi.useFakeTimers({ shouldAdvanceTime: true });
      showPage({ project: { files }, reread: { files: "ready" } });
      expect(screen.getByText("The files are being made")).toBeVisible();
      expect(screen.queryByRole("button", { name: /make/i })).toBeNull();
      expect(approval()).toBeDisabled();

      await vi.advanceTimersByTimeAsync(5000);

      await waitFor(() => expect(approval()).toBeEnabled());
    },
  );

  // Scenario: An approved carousel without files
  it("offers no channel without files", () => {
    showPage({ state: approvedState(), project: { files: "missing" } });
    expect(screen.getByText("The files were not made")).toBeVisible();
    expect(screen.queryByText("PDF in Portuguese")).toBeNull();
    expect(screen.queryByText("Publish now")).toBeNull();
  });

  // Scenario: Files from before the last change
  it("keeps the channels of older files", async () => {
    showPage({
      state: approvedState(),
      project: { files: "owed" },
      company: { publishes: false },
    });
    expect(
      screen.getByText("The files are from before the last change"),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Make them again now" }),
    ).toBeEnabled();
    expect(screen.queryByText("The files are ready")).toBeNull();
    expect(await screen.findByText("PDF in Portuguese")).toBeVisible();
  });
});
