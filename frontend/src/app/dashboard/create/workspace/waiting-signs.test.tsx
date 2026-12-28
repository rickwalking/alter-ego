import { act } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@/test/utils";
import { deferred } from "@/test/deferred";
import en from "@/i18n/locales/en.json";
import type {
  CreateWorkflowControlsProps,
  GenerationLogView,
} from "@/modules/editorial";
import { INITIAL_CREATE_FORM_STATE } from "@/app/dashboard/create/types";
import { CreateGenerationLog } from "./create-generation-log";
import type { ChoicesLoad } from "./labeled-select";
import { CreateModeSection } from "./create-mode-section";
import {
  CreatePhotoSection,
  type CreatePhotoSectionProps,
} from "./create-photo-section";
import { CreateSourceMaterials } from "./create-source-materials";
import { CreateThemeSection } from "./create-theme-section";
import { CreateWorkflowControls } from "./create-workflow-controls";
import { CreateFormStatus } from "./select-skeleton";

const authenticatedFetch = vi.hoisted(() =>
  vi.fn<(...args: unknown[]) => Promise<Response>>(),
);
vi.mock("@/lib/authenticated-fetch", () => ({ authenticatedFetch }));

const LOADING = en.studioLoading;

function load(patch: Partial<ChoicesLoad> = {}): ChoicesLoad {
  return { loading: false, error: null, refetch: vi.fn(), ...patch };
}
const T = en.editorialWorkflow;

function controls(
  patch: Partial<CreateWorkflowControlsProps> = {},
): CreateWorkflowControlsProps {
  return {
    state: {
      project_id: "p1",
      current_phase: "outline",
      phase_status: "awaiting_human",
    } as CreateWorkflowControlsProps["state"],
    showLiveControls: true,
    loading: false,
    feedback: "shorter",
    setFeedback: vi.fn(),
    feedbackError: null,
    setFeedbackError: vi.fn(),
    sendBackTarget: "content",
    setSendBackTarget: vi.fn(),
    handleRevise: vi.fn(),
    approve: vi.fn(),
    presentationApproveBlocked: false,
    ...patch,
  };
}

const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });

// Scenario: Only the pressed button looks busy
describe("the decision of a step", () => {
  it.each([
    [T.actions.approve, T.actions.requestRevision],
    [T.actions.requestRevision, T.actions.approve],
  ])("%s shows its work and closes the other", (pressed, other) => {
    const { rerender } = render(<CreateWorkflowControls {...controls()} />);
    fireEvent.click(button(pressed));
    rerender(<CreateWorkflowControls {...controls({ loading: true })} />);
    expect(button(pressed)).toHaveAttribute("aria-busy", "true");
    expect(button(other)).toHaveAttribute("aria-busy", "false");
    expect(button(other)).toBeDisabled();
    rerender(<CreateWorkflowControls {...controls()} />);
    expect(button(pressed)).toBeEnabled();
  });

  it("does not look busy when the wish is empty", () => {
    const empty = { feedback: " " };
    const { rerender } = render(
      <CreateWorkflowControls {...controls(empty)} />,
    );
    fireEvent.click(button(T.actions.requestRevision));
    rerender(
      <CreateWorkflowControls {...controls({ ...empty, loading: true })} />,
    );
    expect(button(T.actions.requestRevision)).toHaveAttribute(
      "aria-busy",
      "false",
    );
  });
});

function answer(status: number, items: unknown = []): Response {
  return new Response(JSON.stringify({ items }), { status });
}

const SOURCES = ["First", "Second"].map((title) => ({
  id: title,
  title,
  content: "body",
  source_type: "note",
  extracted_key_points: [],
}));

describe("the sources of a carousel", () => {
  beforeEach(() => {
    authenticatedFetch.mockReset();
  });

  // Scenario: The first load shows the shape of the content
  // Scenario: An empty list is not a loading sign
  it("shows shapes first, and the empty words only after the answer", async () => {
    const pending = deferred<Response>();
    authenticatedFetch.mockReturnValue(pending.promise);
    render(<CreateSourceMaterials projectId="p1" />);
    expect(screen.getByRole("status")).toHaveTextContent(LOADING.sources);
    expect(screen.queryByText(T.noSources)).not.toBeInTheDocument();
    act(() => pending.resolve(answer(200)));
    expect(await screen.findByText(T.noSources)).toBeVisible();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  // Scenario: A failed load is not a loading sign
  it("shows the error without the empty words", async () => {
    authenticatedFetch.mockResolvedValue(answer(500));
    render(<CreateSourceMaterials projectId="p1" />);
    expect(await screen.findByText("Failed to load sources")).toBeVisible();
    expect(screen.queryByText(T.noSources)).not.toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  // Scenario: A refresh keeps the content on the screen
  it("keeps the sources while it reads them again", async () => {
    authenticatedFetch.mockResolvedValueOnce(answer(200, SOURCES));
    render(<CreateSourceMaterials projectId="p1" />);
    await screen.findByText("First");
    authenticatedFetch.mockReturnValue(new Promise(() => undefined));
    fireEvent.click(button(T.actions.refresh));
    expect(screen.getByText("First")).toBeVisible();
    expect(screen.getByRole("status")).toHaveTextContent(LOADING.updating);
    expect(button(T.actions.refresh)).toBeDisabled();
  });

  // Scenario: Only the pressed button looks busy
  // Scenario: An error brings the button back
  it("marks the source that is read, and brings it back on failure", async () => {
    authenticatedFetch.mockResolvedValueOnce(answer(200, SOURCES));
    render(<CreateSourceMaterials projectId="p1" />);
    await screen.findByText("First");
    const pending = deferred<Response>();
    authenticatedFetch.mockReturnValue(pending.promise);
    const [first, second] = screen.getAllByRole("button", {
      name: T.actions.extract,
    });
    fireEvent.click(first!);
    expect(first).toHaveAttribute("aria-busy", "true");
    expect(second).toHaveAttribute("aria-busy", "false");
    expect(second).toBeDisabled();
    act(() => pending.resolve(answer(500)));
    expect(await screen.findByText("Extraction failed")).toBeVisible();
    expect(first).toBeEnabled();
  });
});

function photoProps(
  patch: Partial<CreatePhotoSectionProps>,
): CreatePhotoSectionProps {
  return {
    photos: [],
    selectedId: "",
    onSelect: vi.fn(),
    onUpload: vi.fn(),
    uploading: false,
    uploadFailed: false,
    onDelete: vi.fn(),
    deleting: false,
    deleteBlockedBy: null,
    deleteFailed: false,
    ...patch,
  };
}

describe("the photo library of the create form", () => {
  // Scenario: The first load shows the shape of the content
  it("shows shapes, not the empty words, while the photos load", () => {
    render(<CreatePhotoSection {...photoProps({ loading: true })} />);
    expect(screen.getByRole("status")).toHaveTextContent(LOADING.photos);
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
  });

  // Scenario: A failed load is not a loading sign
  it("says that the photos could not be loaded", () => {
    render(<CreatePhotoSection {...photoProps({ loadFailed: true })} />);
    expect(screen.getByRole("alert")).toHaveTextContent(
      en.create.photo.loadFailed,
    );
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
  });
});

// Scenario: The first load shows the shape of the content
describe("the choices of the create form", () => {
  it("holds the place of the persona and the rubric", () => {
    const props = {
      form: INITIAL_CREATE_FORM_STATE,
      onChange: vi.fn(),
      personas: [],
      rubrics: [],
    };
    const { rerender } = render(
      <CreateModeSection
        {...props}
        personasLoad={load({ loading: true })}
        rubricsLoad={load({ loading: true })}
      />,
    );
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
    expect(screen.getByText(en.create.mode.personaLabel)).toBeVisible();
    rerender(<CreateModeSection {...props} />);
    expect(screen.getAllByRole("combobox")).toHaveLength(2);
  });

  // Scenario: The choices of the form cannot be read
  it.each(["personas", "rubrics"] as const)(
    "says that the %s could not be read, and keeps the selects",
    (what) => {
      const refetch = vi.fn();
      const failed = load({ error: "down", refetch });
      render(
        <CreateModeSection
          form={INITIAL_CREATE_FORM_STATE}
          onChange={vi.fn()}
          personas={[]}
          rubrics={[]}
          personasLoad={what === "personas" ? failed : load()}
          rubricsLoad={what === "rubrics" ? failed : load()}
        />,
      );
      expect(screen.getAllByRole("combobox")).toHaveLength(2);
      expect(screen.getByRole("alert")).toHaveTextContent(en.loadProblem[what]);
      fireEvent.click(
        screen.getByRole("button", { name: en.loadProblem.retry }),
      );
      expect(refetch).toHaveBeenCalledOnce();
    },
  );

  it("holds the place of the theme", () => {
    render(
      <CreateThemeSection
        form={INITIAL_CREATE_FORM_STATE}
        onChange={vi.fn()}
        themeOptions={[]}
        themesLoading
      />,
    );
    expect(screen.getAllByRole("combobox")).toHaveLength(1);
    expect(screen.getByTestId("select-skeleton")).toHaveAttribute(
      "aria-hidden",
      "true",
    );
  });

  it("says once that the form is on its way, and stops after", () => {
    const { rerender } = render(<CreateFormStatus lists={[false, true]} />);
    expect(screen.getByRole("status")).toHaveTextContent(LOADING.createForm);
    rerender(<CreateFormStatus lists={[false, false]} />);
    expect(screen.getByRole("status")).toBeEmptyDOMElement();
  });
});

// Scenario: The first load shows the shape of the content
it("shows the shapes of the runs before the log arrives", () => {
  const query = {
    data: undefined,
    isLoading: true,
    isError: false,
    hasNextPage: false,
    isFetchingNextPage: false,
    fetchNextPage: vi.fn(),
  } as unknown as GenerationLogView;
  render(<CreateGenerationLog query={query} />);
  expect(screen.getByRole("status")).toHaveTextContent(LOADING.log);
  expect(
    screen.queryByText(en.create.generationLog.empty),
  ).not.toBeInTheDocument();
});
