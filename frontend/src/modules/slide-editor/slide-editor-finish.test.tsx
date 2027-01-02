/** Gherkin: tests/features/edit-approved-slides-ae0755.feature, tests/features/slide-editor-ae0710.feature, edit-after-approval-ae0716.feature, true-states-ae0718.feature, finish-after-reload-ae0723.feature */
import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { RUNNING_POLL_MS } from "./constants";
import { OpenEditorLink, SlideEditorPage } from "./index";

const push = vi.hoisted(() => vi.fn<(href: string) => void>());
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

const REFUSED = 422;
const CONFLICT = 409;
const SAVED = { timeout: 4000 };
let api: SlideEditorApi;

const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(button(name));
const finishButton = (): HTMLElement => button(/^Finish/);

const saveButton = (): HTMLElement => button(/^Save changes/);

async function typeTitle(text: string): Promise<void> {
  if (!screen.queryByRole("textbox", { name: "Text" })) {
    await press(/^Title/);
  }
  fireEvent.change(screen.getByRole("textbox", { name: "Text" }), {
    target: { value: text },
  });
}

function render(): void {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
}

async function open(): Promise<void> {
  render();
  await screen.findByRole("heading", { name: "Seguro de vida" });
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("finishing", () => {
  // Scenario: Finishing a finished carousel
  // Scenario: A finished carousel is saved again
  it("makes the files of a changed carousel and says they are ready", async () => {
    api.stage = "finished";
    api.approveAll();
    await open();
    expect(screen.getByText("Nothing new to save")).toBeInTheDocument();
    expect(saveButton()).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Approve slide" })).toBeNull();

    await typeTitle("Outro");
    expect(button("Slide 1: Changed")).toBeInTheDocument();
    expect(await screen.findByText("Draft", {}, SAVED)).toBeVisible();
    await press(/^Save changes/);
    await screen.findByText("The new files are ready.");
    expect(api.finished).toBe(1);
    expect(api.slides[0]).toMatchObject({ approved: true });
    expect(api.slides[0]?.texts.pt?.heading).toBe("Outro");
    expect(
      screen.getByRole("link", { name: /See and publish/ }),
    ).toHaveAttribute("href", DASHBOARD_ROUTES.CREATE_REVIEW(EDITED_PROJECT));
    expect(saveButton()).toBeDisabled();
  });

  // Scenario: A check holds the changed slide
  it("shows the slide that cannot be saved, and makes nothing", async () => {
    api.stage = "finished";
    api.approveAll();
    await open();
    await typeTitle("Descubra tudo o que ninguém conta sobre isso");
    await press("Next slide");
    await typeTitle("Outro");
    await press(/^Save changes/);
    await screen.findByText(/Slide 1 has something to fix before saving/);
    expect(screen.getByText("Slide 1 of 2")).toBeInTheDocument();
    expect(api.finished).toBe(0);
    await typeTitle("Curto");
    expect(screen.queryByText(/has something to fix/)).toBeNull();
    await press(/^Save changes/);
    await screen.findByText("The new files are ready.");
    expect(api.slides.map((one) => one.texts.pt?.heading)).toEqual([
      "Curto",
      "Outro",
    ]);
  });

  // Scenario: A change taken back
  it("has nothing to save when the change is undone", async () => {
    api.stage = "finished";
    api.approveAll();
    await open();
    await typeTitle("Outro");
    expect(saveButton()).toBeEnabled();
    await press("Undo");
    expect(saveButton()).toBeDisabled();
    expect(button("Slide 1: Approved")).toBeInTheDocument();
  });

  // Scenario: The carousel is already on Instagram
  it.each([true, false])("says that a post stays as it is: %s", async (on) => {
    api.stage = "finished";
    api.onInstagram = on;
    await open();
    expect(screen.queryByText(/already on Instagram/) !== null).toBe(on);
  });

  // Scenario: A published carousel is opened
  it.each([true, false])(
    "says at once whether texts stay: %s",
    async (final) => {
      api.stage = "finished";
      api.textsFinal = final;
      await open();
      const notice = screen.queryByText(
        /Portuguese texts can no longer change/,
      );
      expect(notice !== null).toBe(final);
    },
  );

  // Scenario: Published texts are closed
  it("closes the Portuguese texts and leaves the English ones open", async () => {
    api.stage = "finished";
    api.textsFinal = true;
    api.approveAll();
    await open();
    await press(/^Title/);
    expect(screen.getByLabelText("Text")).toHaveAttribute("readonly");
    expect(screen.queryByText(/^Ask /)).toBeNull();
    await press("en");
    expect(screen.getByLabelText("Text")).not.toHaveAttribute("readonly");
    expect(screen.getAllByText(/^Ask /)).not.toHaveLength(0);
  });

  // Scenario: A published text was changed before
  it("names the slide and puts the published text back", async () => {
    api.stage = "finished";
    api.textsFinal = true;
    api.approveAll();
    api.published = { 1: { heading: "Publicado" }, 2: {} };
    await open();
    expect(screen.getByText(/On slide 1 the Portuguese/)).toBeVisible();
    await press("Put the published text back");
    expect(screen.queryByText(/On slide 1 the Portuguese/)).toBeNull();
    await waitFor(() =>
      expect(api.slides[0]?.texts.pt?.heading).toBe("Publicado"),
    );
  });

  // Scenario: The files were refused
  it("goes on naming the slides the files do not show", async () => {
    api.stage = "finished";
    api.approveAll();
    api.changed = true;
    api.ownChanged = [2];
    await open();
    expect(button("Slide 1: Approved")).toBeInTheDocument();
    expect(button("Slide 2: Changed")).toBeInTheDocument();
  });

  // Scenario: A finished carousel that needs an approval again
  it("says that the new texts have to be approved", async () => {
    api.stage = "finished";
    api.approveAll();
    api.changed = true;
    api.instead.finish = () => {
      api.changed = false;
      return HttpResponse.json({ outcome: "approval_needed" });
    };
    await open();
    await press(/^Save changes/);
    await screen.findByText(/has to be approved again/);
    expect(
      screen.getByRole("link", { name: "Review and approve it" }),
    ).toHaveAttribute(
      "href",
      DASHBOARD_ROUTES.CREATE_WORKSPACE(EDITED_PROJECT),
    );
    expect(screen.queryByText("The new files are ready.")).toBeNull();
    expect(push).not.toHaveBeenCalled();
  });

  // Scenario: Finishing before the final approval
  it("goes back to the carousel while its review goes on", async () => {
    await open();
    await press("Approve slide");
    await screen.findByRole("button", { name: "Slide 1: Approved" });
    expect(finishButton()).toBeDisabled();
    await screen.findByRole("button", { name: "Approve slide" });
    await press("Approve slide");
    await press("Finish and continue");
    await waitFor(() =>
      expect(push).toHaveBeenCalledWith(
        DASHBOARD_ROUTES.CREATE_WORKSPACE(EDITED_PROJECT),
      ),
    );
    expect(api.slides.every((one) => one.approved)).toBe(true);
  });

  // Scenario: Finishing is refused
  it.each([
    [
      { detail: { code: "slides_held", slide_index: 2, issues: [] } },
      REFUSED,
      /still has to be fixed on this slide/,
      "Slide 2 of 2",
    ],
    // Scenario: A text that stops the files is named
    [
      {
        detail: {
          code: "text_too_large_for_slide",
          slide_index: 2,
          issues: [],
        },
      },
      REFUSED,
      /does not fit on this slide/,
      "Slide 2 of 2",
    ],
    // Scenario: A published carousel keeps its texts
    [
      { detail: { code: "carousel_published", slide_index: null, issues: [] } },
      REFUSED,
      /already published/,
      "Slide 1 of 2",
    ],
    [
      { detail: "persona_score_too_low" },
      REFUSED,
      /do not sound like the persona/,
      "Slide 1 of 2",
    ],
    [{}, 500, /files could not be made/, "Slide 1 of 2"],
  ])("says why: %j", async (...[body, status, message, position]) => {
    api.approveAll();
    api.instead.finish = () => HttpResponse.json(body, { status });
    await open();
    await press(/^Finish/);
    expect(await screen.findByText(message)).toBeInTheDocument();
    expect(screen.getByText(position)).toBeInTheDocument();
    expect(push).not.toHaveBeenCalled();
  });

  // Scenario: The slides changed after the page was opened
  it("shows the slides as they are now, with nothing lost", async () => {
    api.stage = "finished";
    api.approveAll();
    api.changed = true;
    api.instead.finish = () => {
      api.saveElsewhere(1, "De outra pessoa");
      return HttpResponse.json(
        { detail: "slide_draft_changed" },
        { status: CONFLICT },
      );
    };
    await open();
    await press(/^Save changes/);
    await screen.findByText(/changed after this page was opened/);
    await screen.findByRole("button", { name: /Title\s*De outra pessoa/ });
    expect(screen.queryByText(/Someone else changed/)).toBeNull();
    expect(screen.getByText("Draft")).toBeInTheDocument();
    expect(api.saves).toEqual([]);
  });

  // Scenario: The editor says what the files are at
  it.each([
    ["missing", "The files were not made yet. Save to make them.", 0],
    ["owed", /files are from before the last change/, 1],
  ] as const)("names files that are %s", async (files, words, asks) => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    api.stage = "finished";
    api.approveAll();
    api.filesPending = true;
    api.files = files;
    await open();
    expect(await screen.findByText(words)).toBeVisible();
    expect(saveButton()).toBeEnabled();
    let asked = 0;
    api.instead.open = () => {
      asked += 1;
      return HttpResponse.json(api.state());
    };
    await vi.advanceTimersByTimeAsync(RUNNING_POLL_MS);
    expect(asked).toBe(asks);
  });

  // Scenario: The page is loaded again while the files are made
  it("waits for the files of a finish it did not see", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    api.stage = "finished";
    api.approveAll();
    api.changed = true;
    api.instead.finish = () => {
      api.changed = false;
      api.filesPending = true;
      return HttpResponse.json(
        { detail: "slide_draft_changed" },
        { status: CONFLICT },
      );
    };
    await open();
    fireEvent.click(saveButton());
    await screen.findByText(/files are from before the last change/);
    expect(saveButton()).toBeEnabled();
    api.filesPending = false;
    await vi.advanceTimersByTimeAsync(RUNNING_POLL_MS);
    await screen.findByText("Nothing new to save");
    expect(
      screen.queryByText(/files are from before the last change/),
    ).toBeNull();
    expect(saveButton()).toBeDisabled();
    vi.useRealTimers();
  });

  it("does not finish while the last change cannot be saved", async () => {
    api.slides = api.slides.map((one) => ({
      ...one,
      approved: one.index === 2,
    }));
    await open();
    api.instead.save = () => HttpResponse.error();
    await press("Approve slide");
    await waitFor(() => expect(finishButton()).toBeEnabled());
    await press(/^Finish/);
    await screen.findByText(/could not be saved/);
    expect(api.finished).toBe(0);
  });
});

describe("while something else is on", () => {
  // Scenario: A run is on
  it("locks the slides and opens the new ones afterwards", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    api.running = true;
    await open();
    expect(screen.getByText(/is being made/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Approve slide" })).toBeNull();
    api.running = false;
    api.basedOn = "second";
    api.saveElsewhere(1, "Reescrito");
    await vi.advanceTimersByTimeAsync(RUNNING_POLL_MS);
    await screen.findByRole("button", { name: /Title\s*Reescrito/ });
    expect(button("Approve slide")).toBeInTheDocument();
    vi.useRealTimers();
  });

  // Scenario: A run is on
  it("keeps a change made just before a run and saves it afterwards", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    await open();
    api.running = true;
    api.instead.save = () =>
      HttpResponse.json(
        { detail: "resume_already_in_progress" },
        { status: CONFLICT },
      );
    fireEvent.click(button(/^Title/));
    fireEvent.change(screen.getByRole("textbox", { name: "Text" }), {
      target: { value: "Quase" },
    });
    await screen.findByText(/is being made/, {}, { timeout: 4000 });
    api.running = false;
    delete api.instead.save;
    await vi.advanceTimersByTimeAsync(RUNNING_POLL_MS);
    await waitFor(() => expect(api.slides[0]?.texts.pt?.heading).toBe("Quase"));
    vi.useRealTimers();
  });

  it("asks about a run that starts while finishing", async () => {
    api.approveAll();
    api.instead.finish = () => {
      api.running = true;
      return HttpResponse.json(
        { detail: "resume_already_in_progress" },
        { status: CONFLICT },
      );
    };
    await open();
    await press(/^Finish/);
    expect(await screen.findByText(/is being made/)).toBeInTheDocument();
  });

  // Scenario: The pictures are being reviewed
  it("lets the texts change and the slides be approved", async () => {
    api.stage = "pictures";
    await open();
    expect(screen.getByRole("button", { name: "Approve slide" })).toBeEnabled();
    await press(/^Title/);
    expect(screen.getByRole("textbox", { name: "Text" })).not.toHaveAttribute(
      "readonly",
    );
  });
});

describe("opening", () => {
  // Scenario: The way to the editor
  it("is offered once the slides are written", () => {
    const { rerender } = renderWithProviders(
      <OpenEditorLink projectId={EDITED_PROJECT} ready={false} />,
    );
    expect(screen.queryByRole("link")).toBeNull();
    rerender(<OpenEditorLink projectId={EDITED_PROJECT} ready />);
    expect(
      screen.getByRole("link", { name: /Edit the slides/ }),
    ).toHaveAttribute("href", DASHBOARD_ROUTES.CREATE_EDITOR(EDITED_PROJECT));
  });

  // Scenario: The slides cannot be opened
  it("says that the slides cannot be edited yet", async () => {
    api.instead.open = () =>
      HttpResponse.json(
        { detail: { code: "slides_not_ready", slide_index: null, issues: [] } },
        { status: REFUSED },
      );
    render();
    expect(await screen.findByText(/cannot be edited yet/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
    expect(screen.getByRole("link", { name: /Back/ })).toHaveAttribute(
      "href",
      DASHBOARD_ROUTES.CREATE_WORKSPACE(EDITED_PROJECT),
    );
  });

  // Scenario: The slides cannot be opened
  it("tries again when they could not be read", async () => {
    api.instead.open = () => HttpResponse.json({}, { status: 500 });
    render();
    await screen.findByText(/could not be opened/);
    delete api.instead.open;
    await press("Try again");
    expect(
      await screen.findByRole("heading", { name: "Seguro de vida" }),
    ).toBeInTheDocument();
  });

  // Scenario: The slides cannot be opened
  it("draws again when the drawing failed", async () => {
    api.instead.draw = () => HttpResponse.json({}, { status: 500 });
    await open();
    await screen.findByText(/could not be drawn/);
    delete api.instead.draw;
    await press("Try again");
    await waitFor(() =>
      expect(screen.getByTitle(/type on a text/)).toBeInTheDocument(),
    );
  });
});
