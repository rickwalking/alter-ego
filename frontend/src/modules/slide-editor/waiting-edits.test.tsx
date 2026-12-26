import { screen, waitFor } from "@testing-library/react";
import { HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { WAITING_EDITS_POLL_MS } from "./constants";
import { WaitingEditsNotice } from "./index";

/** Gherkin: tests/features/page-bugs-ae0713.feature */

let api: SlideEditorApi;
let opened: number;

function show(): void {
  const answer = api.instead.open;
  api.instead.open = () => {
    opened += 1;
    return answer?.() ?? HttpResponse.json(api.state());
  };
  api.serve();
  renderWithProviders(
    <WaitingEditsNotice projectId={EDITED_PROJECT} step="content:3" />,
  );
}

const settled = (): Promise<void> => waitFor(() => expect(opened).toBe(1));

describe("the approval beside the slide editor", () => {
  beforeEach(() => {
    api = new SlideEditorApi();
    opened = 0;
  });

  // Scenario: Approving while changes wait in the slide editor
  // Scenario: Changes wait at the final review
  it.each(["review", "finished"] as const)(
    "says that changes wait: %s",
    async (stage) => {
      api.changed = true;
      api.stage = stage;
      show();
      expect(await screen.findByRole("status")).toHaveTextContent(
        "If you approve now, they are left out.",
      );
      expect(
        screen.getByRole("link", { name: "Finish or undo the changes" }),
      ).toHaveAttribute("href", DASHBOARD_ROUTES.CREATE_EDITOR(EDITED_PROJECT));
    },
  );

  // Scenario: Approving while changes wait in the slide editor
  it.each([
    ["nothing changed", { changed: false }],
    ["the pictures come first", { changed: true, stage: "pictures" }],
  ] as const)("says nothing when %s", async (_name, state) => {
    Object.assign(api, state);
    show();
    await settled();
    await Promise.resolve();
    expect(screen.queryByRole("status")).toBeNull();
  });

  // Scenario: Approving while changes wait in the slide editor
  it("follows an editor that is open in another window", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    show();
    await settled();
    api.changed = true;
    await vi.advanceTimersByTimeAsync(WAITING_EDITS_POLL_MS);
    expect(await screen.findByRole("status")).toBeVisible();
    api.changed = false;
    await vi.advanceTimersByTimeAsync(WAITING_EDITS_POLL_MS);
    await waitFor(() => expect(screen.queryByRole("status")).toBeNull());
    vi.useRealTimers();
  });

  // Scenario: Approving while changes wait in the slide editor
  it("says nothing when the slides cannot be read", async () => {
    api.instead.open = () => new HttpResponse(null, { status: 409 });
    show();
    await settled();
    expect(screen.queryByRole("status")).toBeNull();
  });
});
