/** Gherkin: tests/features/slides-step-ae0742.feature */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_TRANSPORT_MODE,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import type { SlidePictures } from "@/schemas/slide-editor";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import type { CreateWorkflowApi } from "./create-workflow-panel-state";
import { SlidesStep } from "./slides-step";
import { SlidesStepTools } from "./slides-step-tools";

const push = vi.hoisted(() => vi.fn<(href: string) => void>());
vi.unmock("next-intl");
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

const POLL_WAIT = { timeout: 8000 };
const REFUSED = 422;

function carousel(
  overrides: Partial<EditorialWorkflowState> = {},
): EditorialWorkflowState {
  const slide = { slide_type: "content", presentation_pt: {} };
  return {
    project_id: EDITED_PROJECT,
    current_phase: EDITORIAL_PHASES.IMAGES,
    phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    research_findings: [],
    outline: [],
    slide_drafts: [],
    localized_slides: [1, 2].map((slide_index) => ({
      ...slide,
      slide_index,
      presentation_en: {},
    })),
    status: "draft",
    ...overrides,
  };
}

const drawingTwo = carousel({
  current_phase: EDITORIAL_PHASES.DESIGN,
  phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS,
  phase_progress: {
    phase: "generating_images",
    label: "",
    slides: [
      { number: 1, status: "done" },
      { number: 2, status: "in_flight" },
    ],
  },
});

function workflowOf(
  state: EditorialWorkflowState,
  overrides: Partial<CreateWorkflowApi> = {},
): CreateWorkflowApi {
  const answer = (): Promise<EditorialWorkflowState> => Promise.resolve(state);
  return {
    state,
    phaseEvents: [],
    loading: false,
    error: null,
    transportMode: EDITORIAL_WORKFLOW_TRANSPORT_MODE.SSE,
    reconnectLiveUpdates: vi.fn(),
    start: vi.fn(answer),
    resume: vi.fn(answer),
    refreshState: vi.fn(answer),
    approve: vi.fn(answer),
    revise: vi.fn(answer),
    awaitingHumanReview:
      state.phase_status === WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    hasActiveWorkflow: true,
    settling: false,
    runningAction: null,
    ...overrides,
  };
}

let api: SlideEditorApi;

const pictures = (
  state: SlidePictures["state"],
  reason: string | null = null,
  detail = "",
): SlidePictures => ({ state, reason, detail, low_voice: [] });

const step = (workflow: CreateWorkflowApi): React.ReactElement => (
  <SlidesStep
    projectId={EDITED_PROJECT}
    workflow={workflow}
    fontClassName="font"
  />
);

async function open(
  workflow: CreateWorkflowApi,
): Promise<ReturnType<typeof renderWithProviders>> {
  api.serve();
  const page = renderWithProviders(step(workflow));
  await screen.findByTitle(/type on a text to change it/);
  return page;
}

const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });

beforeEach(() => {
  api = new SlideEditorApi();
  push.mockClear();
});

describe("the pictures on the way", () => {
  // Scenario: The designer draws while a person edits
  it("says who draws what, and lets the texts change", async () => {
    api.running = false;
    api.pictures = pictures("making");
    api.withoutPicture = [1, 2];
    await open(workflowOf(drawingTwo));

    const box = screen.getByTestId("run-progress-banner");
    expect(box).toHaveTextContent(/drawing slide 2/i);
    expect(within(box).getByTestId("run-facts")).toHaveTextContent(
      "1 of 2 pictures ready",
    );
    expect(screen.getByText("Drawing")).toBeInTheDocument();
    expect(screen.getByText("In line")).toBeInTheDocument();
    expect(button("Approve slide")).toBeDisabled();
    expect(button(/^Finish/)).toBeDisabled();

    await userEvent.click(button(/^Title/));
    fireEvent.change(screen.getByRole("textbox", { name: "Text" }), {
      target: { value: "Outro" },
    });
    await waitFor(
      () => expect(api.slides[0]?.texts.pt?.heading).toBe("Outro"),
      POLL_WAIT,
    );
  });

  // Scenario: Every picture is ready
  it("says that all are there, and opens the approval", async () => {
    await open(workflowOf(carousel()));
    expect(
      screen.getByText(
        "The 2 pictures are ready. Check each slide and approve it.",
      ),
    ).toBeInTheDocument();
    expect(button("Approve slide")).toBeEnabled();
  });

  // Scenario: The designer says which pictures changed
  it("tells which pictures the last wish changed", async () => {
    const answer = { outcome: "changed", said: "", added: 0, removed: 0 };
    await open(
      workflowOf(
        carousel({
          round_answers: { images: { ...answer, slides: [2] } },
        } as Partial<EditorialWorkflowState>),
      ),
    );
    expect(screen.getByText(/I redid the pictures/)).toBeInTheDocument();
    expect(screen.getByTestId("run-facts")).toHaveTextContent(
      "Slide 2 changed",
    );
    expect(screen.queryByText(/pictures are ready/)).toBeNull();
  });

  // Scenario: The writer says what changed in the texts
  it("tells which texts the last wish changed", async () => {
    const answer = { outcome: "partly", said: "I kept your title." };
    await open(
      workflowOf(
        carousel({
          current_phase: EDITORIAL_PHASES.CONTENT,
          round_answers: {
            content: { ...answer, added: 0, removed: 0, slides: [2] },
          },
        } as Partial<EditorialWorkflowState>),
      ),
    );
    expect(screen.getByText(/I kept your title/)).toBeInTheDocument();
    expect(screen.getByTestId("run-facts")).toHaveTextContent(
      "Slide 2 changed",
    );
  });

  // Scenario: Slides that were named and stayed
  it("tells which slides that were named did not change", async () => {
    const answer = { outcome: "partly", said: "I changed slide 1." };
    await open(
      workflowOf(
        carousel({
          current_phase: EDITORIAL_PHASES.CONTENT,
          round_answers: {
            content: {
              ...answer,
              added: 0,
              removed: 0,
              slides: [1],
              stayed: [2, 4],
            },
          },
        } as Partial<EditorialWorkflowState>),
      ),
    );
    expect(screen.getByTestId("run-facts")).toHaveTextContent(
      "Slide 1 changed · Slides 2, 4 did not change",
    );
  });

  // Scenario: A slide that does not exist
  it.each([
    [[], [99], "There is no slide 99 in this carousel"],
    [
      [1],
      [12, 99],
      "Slide 1 changed · There are no slides 12, 99 in this carousel",
    ],
  ])("with %j changed it tells about %j", async (slides, unknown, told) => {
    const answer = { outcome: "partly", said: "", added: 0, removed: 0 };
    const content = { ...answer, slides, stayed: [], unknown };
    await open(
      workflowOf(
        carousel({
          current_phase: EDITORIAL_PHASES.CONTENT,
          round_answers: { content },
        } as Partial<EditorialWorkflowState>),
      ),
    );
    expect(screen.getByTestId("run-facts")).toHaveTextContent(told);
  });

  // Scenario: New texts show by themselves
  it("shows new texts once the change is done, without a reload", async () => {
    const asked = workflowOf(
      carousel({ current_phase: EDITORIAL_PHASES.CONTENT, lock_version: 1 }),
    );
    const { rerender } = await open(asked);
    api.basedOn = "second";
    api.saveElsewhere(1, "Reescrito");
    rerender(
      step(
        workflowOf(
          carousel({
            current_phase: EDITORIAL_PHASES.CONTENT,
            lock_version: 2,
          }),
        ),
      ),
    );
    expect(
      await screen.findByRole("button", { name: /^Title\s*Reescrito/ }),
    ).toBeVisible();
  });

  // Scenario: The writer changes texts while a person waits
  it("says which slides the writer is changing", async () => {
    api.running = true;
    await open(
      workflowOf(
        carousel({
          current_phase: EDITORIAL_PHASES.CONTENT,
          phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS,
          run_work: { act: "changing", slides: [2] },
        }),
      ),
    );
    expect(screen.getByTestId("run-progress-banner")).toHaveTextContent(
      /only what you asked for on slide 2/,
    );
  });

  // Scenario: The page looks again when the pictures get further
  it("has the page read the carousel again", async () => {
    api.pictures = pictures("starting");
    const workflow = workflowOf(
      carousel({ current_phase: EDITORIAL_PHASES.CONTENT }),
    );
    await open(workflow);
    expect(workflow.refreshState).not.toHaveBeenCalled();
    api.pictures = pictures("ready");
    await waitFor(
      () => expect(workflow.refreshState).toHaveBeenCalled(),
      POLL_WAIT,
    );
  });

  it("offers to connect again when the news stop", async () => {
    const workflow = workflowOf(carousel(), {
      transportMode: EDITORIAL_WORKFLOW_TRANSPORT_MODE.DISCONNECTED,
    });
    await open(workflow);
    await userEvent.click(button("Retry"));
    expect(workflow.reconnectLiveUpdates).toHaveBeenCalledTimes(1);
  });
});

describe("the pictures that wait for a person", () => {
  const content = carousel({ current_phase: EDITORIAL_PHASES.CONTENT });

  // Scenario: The pictures wait for a person
  it("says why and starts them", async () => {
    api.pictures = pictures("held", "voice_not_scored");
    await open(workflowOf(content));
    expect(screen.getByRole("alert")).toHaveTextContent(/was not measured/);
    await userEvent.click(button("Create the pictures like this"));
    await waitFor(() => expect(api.picturesAsked).toBe(1));
    await waitFor(() =>
      expect(screen.queryByText(/was not measured/)).toBeNull(),
    );
  });

  // Scenario: The slides with a low voice score are named
  it("names the slides whose text holds the pictures", async () => {
    api.pictures = {
      ...pictures("held", "voice_score", "61"),
      low_voice: [
        { slide_index: 2, score: 61 },
        { slide_index: 8, score: 68 },
      ],
    };
    await open(workflowOf(content));
    expect(screen.getByRole("alert")).toHaveTextContent(
      /Low score: ?slide 2 with 61 ?slide 8 with 68/,
    );
  });

  // Scenario: The pictures wait for a person
  it.each([
    ["voice_score_too_low", /voice score is below the minimum/],
    ["something_new", /The pictures did not start/],
  ])("explains the refusal %s", async (code, words) => {
    api.pictures = pictures("held", "a_new_check");
    api.instead.pictures = () =>
      HttpResponse.json(
        { detail: { code, slide_index: null, issues: [] } },
        { status: REFUSED },
      );
    await open(workflowOf(content));
    expect(screen.getByText(/a check did not pass/)).toBeInTheDocument();
    await userEvent.click(button("Create the pictures like this"));
    expect(await screen.findByText(words)).toBeInTheDocument();
  });

  // Scenario: Finishing goes on with the carousel in the same page
  it("stays in the page after finishing", async () => {
    api.approveAll();
    const workflow = workflowOf(carousel());
    await open(workflow);
    await userEvent.click(button(/^Finish/));
    await waitFor(() => expect(workflow.refreshState).toHaveBeenCalled());
    expect(api.finished).toBe(1);
    expect(push).not.toHaveBeenCalled();
  });
});

function tools(state: EditorialWorkflowState, live = true): CreateWorkflowApi {
  const workflow = workflowOf(state);
  renderWithProviders(
    <SlidesStepTools
      projectId={EDITED_PROJECT}
      workflow={workflow}
      live={live}
    />,
  );
  return workflow;
}

describe("a change to the texts", () => {
  // Scenario: A change to the texts is asked for below the editor
  it("is asked for at the texts", async () => {
    const workflow = tools(
      carousel({ current_phase: EDITORIAL_PHASES.CONTENT }),
    );
    const send = "Ask for the change";
    expect(screen.getByText(/wrote by hand stays/)).toBeInTheDocument();
    expect(screen.queryByRole("checkbox")).toBeNull();
    await userEvent.click(button(send));
    expect(screen.getByRole("alert")).toHaveTextContent(/required/i);
    expect(workflow.revise).not.toHaveBeenCalled();

    await userEvent.type(screen.getByRole("textbox"), "less blue");
    expect(screen.queryByRole("alert")).toBeNull();
    await userEvent.click(button(send));
    expect(workflow.revise).toHaveBeenCalledWith("less blue", undefined);
    await waitFor(() => expect(screen.getByRole("textbox")).toHaveValue(""));
  });

  // Scenario: Another version of the texts while the design check holds the pictures
  it("goes back to the texts from the design check", async () => {
    const workflow = tools(
      carousel({ current_phase: EDITORIAL_PHASES.DESIGN }),
    );
    await userEvent.type(screen.getByRole("textbox"), "shorter");
    await userEvent.click(button("Ask for the change"));
    expect(workflow.revise).toHaveBeenCalledWith("shorter", {
      targetPhase: EDITORIAL_PHASES.CONTENT,
    });
  });

  // Scenario: Other texts while the pictures are ready
  it("goes back to the texts while the pictures are ready", async () => {
    const workflow = tools(carousel());
    expect(screen.getByText(/finished pictures stay/)).toBeInTheDocument();
    await userEvent.type(screen.getByRole("textbox"), "new title on slide 2");
    await userEvent.click(button("Ask for the change"));
    expect(workflow.revise).toHaveBeenCalledWith("new title on slide 2", {
      targetPhase: EDITORIAL_PHASES.CONTENT,
    });
  });

  // Scenario: The slides stay open to look at after the step
  // Scenario: Review prompts on the slides step before approving
  it("is not offered later, and what the pictures were asked for stays", () => {
    tools(
      carousel({
        current_phase: EDITORIAL_PHASES.FINAL_REVIEW,
        slide_image_prompts: [
          { slide_index: 1, title: "Hook", image_prompt: "a lamp on a desk" },
        ],
      }),
      false,
    );
    expect(screen.queryByRole("button")).toBeNull();
    expect(screen.getByLabelText("Image prompt for slide 1")).toHaveValue(
      "a lamp on a desk",
    );
  });
});

describe("other pictures", () => {
  const hint = /ask .+ for another picture|another picture/i;

  // Scenario: Below the editor
  it("are asked for in the editor", () => {
    tools(carousel());
    expect(screen.getByText(hint)).toBeInTheDocument();
    expect(screen.queryByRole("checkbox")).toBeNull();
  });

  // Scenario: Who changes the layout
  it("come without another layout, and the page says who changes it", () => {
    tools(carousel({ takes_artwork: false }));
    expect(
      screen.getByText(
        /for another layout, only for pictures\. In the editor you can/,
      ),
    ).toBeInTheDocument();
  });

  // Scenario: A template that draws its own pictures offers none
  it("are not offered when the template draws them", () => {
    tools(carousel({ takes_artwork: false }));
    expect(screen.queryByText(hint)).toBeNull();
  });
});
