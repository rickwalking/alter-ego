/** Gherkin: tests/features/held-slides-ae0775.feature */
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { SlideIssue } from "@/schemas/slide-editor";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
const LIST = "summary_points";
const HALF = `${LIST}[0].body`;
const ICON = "circle-check";
const FEW = /The summary needs more points/;
const START = /^Create the pictures/;
let api: SlideEditorApi;

function finding(overrides: Partial<SlideIssue> = {}): SlideIssue {
  return {
    code: "slop_stock_phrase",
    message: "",
    slide_index: 2,
    locale: "pt",
    field: "body",
    blocking: true,
    ...overrides,
  };
}

const fewPoints = (locale: string): SlideIssue =>
  finding({ code: "summary_points_missing", locale, field: LIST });

function hold(reason: string): void {
  api.pictures = { state: "held", reason, detail: "2", low_voice: [] };
}

async function open(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  fireEvent.load(await screen.findByTitle(/type on a text to change it/));
}

const alert = (): HTMLElement => screen.getByRole("alert");
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const inAlert = (name: string): Promise<void> =>
  userEvent.click(within(alert()).getByRole("button", { name }));

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("what holds the pictures", () => {
  // Scenario: What holds the pictures is named with the way to it
  it("is named, and one click opens the text", async () => {
    hold("quality");
    api.found = [finding(), finding({ slide_index: null, field: null })];
    await open();
    expect(alert()).toHaveTextContent(/Fix this first/);
    expect(
      within(alert()).getAllByText(/This phrase says nothing/),
    ).toHaveLength(2);
    expect(screen.queryByRole("button", { name: START })).toBeNull();
    await inAlert("Slide 2");
    expect(screen.getByText("Slide 2 of 2")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /^Main text/, expanded: true }),
    ).toBeInTheDocument();
  });

  it("is shown before the pictures were ever asked for", async () => {
    api.pictures = { state: "asked", reason: null, detail: "", low_voice: [] };
    api.found = [finding()];
    await open();
    expect(alert()).toHaveTextContent(/Fix this first/);
    expect(screen.queryByRole("button", { name: START })).toBeNull();
  });

  // Scenario: The pictures can be made once the slides are corrected
  it("offers the pictures again after the correction", async () => {
    hold("quality");
    api.changed = true;
    await open();
    expect(alert()).toHaveTextContent(/You changed the slides/);
    await press("Create the pictures");
    await waitFor(() => expect(api.picturesAsked).toBe(1));
  });

  // Scenario: A low voice score needs a change first
  it("offers no pictures for a low voice nobody worked on", async () => {
    hold("voice_score");
    api.pictures.low_voice = [{ slide_index: 2, score: 52 }];
    await open();
    expect(screen.queryByRole("button", { name: START })).toBeNull();
    await inAlert("slide 2 with 52");
    expect(screen.getByText("Slide 2 of 2")).toBeInTheDocument();
  });

  it("offers them once a text changed", async () => {
    hold("voice_score");
    api.changed = true;
    await open();
    expect(
      screen.getByRole("button", { name: "Create the pictures" }),
    ).toBeEnabled();
  });
});

describe("a list with too few points", () => {
  beforeEach(() => {
    const [first, ...others] = api.slides;
    if (first) {
      api.slides = [{ ...first, lists: { [LIST]: [] } }, ...others];
    }
    api.found = ["pt", "en"].map((locale) => ({
      ...fewPoints(locale),
      slide_index: 1,
    }));
  });

  // Scenario: A list with too few points is one finding
  it("is said once for both languages", async () => {
    await open();
    expect(screen.getAllByText(FEW)).toHaveLength(1);
  });

  // Scenario: Missing points can be added from the check
  it("can be filled from the check", async () => {
    await open();
    const checks = screen.getByRole("region", { name: "Before you approve" });
    await userEvent.click(
      within(checks).getByRole("button", { name: "Add a point" }),
    );
    expect(
      screen.getByRole("button", { name: /^Title/, expanded: true }),
    ).toBeInTheDocument();
    await waitFor(
      () => expect(api.slides[0]?.lists[LIST]).toHaveLength(1),
      PATIENT,
    );
    expect(
      within(checks).getByRole("button", { name: "Go to the text" }),
    ).toBeInTheDocument();
  });

  // Scenario: A point that is half written leads to its empty text
  it("leads to the text a half-written point still needs", async () => {
    const [first, ...others] = api.slides;
    const point = { [`${LIST}[0].title`]: "Um", [`${LIST}[0].body`]: "" };
    if (first) {
      const { pt, en } = first.texts;
      const texts = { pt: { ...pt, ...point }, en: { ...en, ...point } };
      api.slides = [{ ...first, texts, lists: { [LIST]: ["eye"] } }, ...others];
    }
    api.found = [{ ...fewPoints("pt"), slide_index: 1, field: HALF }];
    await open();
    const checks = screen.getByRole("region", { name: "Before you approve" });
    expect(within(checks).getAllByRole("button")).toHaveLength(1);
    await userEvent.click(
      within(checks).getByRole("button", { name: "Go to the text" }),
    );
    await userEvent.type(screen.getByRole("textbox"), "Escrito");
    await waitFor(
      () => expect(api.slides[0]?.texts.pt?.[HALF]).toBe("Escrito"),
      PATIENT,
    );
    expect(Object.keys(api.slides[0]?.lists ?? {})).toEqual([LIST]);
  });

  it("adds a point to the list when the named text is gone", async () => {
    api.found = [{ ...fewPoints("pt"), slide_index: 1, field: HALF }];
    await open();
    const checks = screen.getByRole("region", { name: "Before you approve" });
    await userEvent.click(
      within(checks).getByRole("button", { name: "Add a point" }),
    );
    await waitFor(
      () => expect(api.slides[0]?.lists).toEqual({ [LIST]: [ICON] }),
      PATIENT,
    );
  });

  it("offers nothing when the texts are published", async () => {
    api.textsFinal = true;
    await open();
    expect(screen.getAllByText(FEW)).toHaveLength(1);
    expect(screen.queryByRole("button", { name: "Add a point" })).toBeNull();
  });
});

describe("a slide that cannot be approved yet", () => {
  // Scenario: The approval says what it waits for
  it("names the slide that holds the pictures", async () => {
    hold("quality");
    api.withoutPicture = [1, 2];
    api.found = [finding()];
    await open();
    const approve = screen.getByRole("button", { name: "Approve slide" });
    expect(approve).toBeDisabled();
    expect(approve).toHaveAccessibleDescription(/until slide 2 is fixed/);
  });

  it("waits for the picture alone when nothing holds it", async () => {
    api.pictures = { state: "asked", reason: null, detail: "", low_voice: [] };
    api.withoutPicture = [1, 2];
    await open();
    expect(
      screen.getByRole("button", { name: "Approve slide" }),
    ).toHaveAccessibleDescription(/once the picture is on the slide/);
  });
});
