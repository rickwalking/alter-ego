/** Gherkin: tests/features/slide-reword-ae0709.feature */
import {
  act,
  fireEvent,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse } from "msw";
import { beforeEach, expect, it, vi } from "vitest";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { RUNNING_POLL_MS } from "./constants";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

let api: SlideEditorApi;

const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const frame = (): HTMLIFrameElement =>
  screen.getByTitle<HTMLIFrameElement>(/type on a text to change it/);
const field = (): HTMLTextAreaElement =>
  screen.getByRole<HTMLTextAreaElement>("textbox", { name: "Text" });
const wanted = (): HTMLElement =>
  screen.getByRole("textbox", { name: "What to change" });
const box = (name = /^Ask Bia/): Promise<HTMLElement> =>
  screen.findByRole("region", { name });
const suggestion = (): Promise<HTMLElement> => box(/^Bia suggests/);

function drawn(path: string): HTMLElement {
  const found = frame().contentDocument?.querySelector<HTMLElement>(
    `[data-edit="${path}"]`,
  );
  if (!found) {
    throw new Error(`The slide does not show ${path}`);
  }
  return found;
}

/** Open the slides and one text beside them. */
async function open(text: string | RegExp = /^Main text/): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await waitFor(() => expect(frame()).toBeInTheDocument());
  fireEvent.load(frame());
  await waitFor(() =>
    expect(drawn("heading")).toHaveTextContent("Quem recebe"),
  );
  await press(text);
}

/** Select characters of a text on the slide, and go on beside it. */
function selectOnSlide(path: string, start: number, end: number): void {
  const page = frame().contentDocument;
  act(() => {
    const element = drawn(path);
    element.focus();
    const text = element.firstChild ?? element;
    page?.getSelection()?.setBaseAndExtent(text, start, text, end);
    page?.dispatchEvent(new Event("selectionchange"));
    element.blur();
  });
}

function selectBeside(start: number, end: number): void {
  act(() => field().focus());
  field().setSelectionRange(start, end);
  fireEvent(document, new Event("selectionchange"));
}

beforeEach(() => {
  api = new SlideEditorApi();
});

// Scenario: Words selected on the slide
// Scenario: The writer's own name
it("changes only the words selected on the slide, as one step", async () => {
  await open();
  await box();
  selectOnSlide("body", 12, 17);
  expect(within(await box()).getByText("curto")).toBeInTheDocument();
  await press("Simpler");
  const offered = await suggestion();
  expect(offered).toHaveFocus();
  expect(within(offered).getByText("curto").closest("del")).not.toBeNull();
  expect(api.asked[0]).toMatchObject({
    revision: 1,
    slide_index: 1,
    language: "pt",
    path: "body",
    selection: { start: 12, end: 17, words: "curto" },
    wish: "simpler",
    feedback: "",
  });
  expect(api.saves).toHaveLength(0);

  await press("Use this");
  expect(field()).toHaveValue("Um **fato** Outras palavras.");
  await waitFor(() =>
    expect(api.slides[0]?.texts.pt?.body).toBe("Um **fato** Outras palavras."),
  );
  await press("Undo");
  expect(field()).toHaveValue("Um **fato** curto.");
});

// Scenario: Words selected beside the slide
it("takes whole words, and the whole text when asked to", async () => {
  await open();
  selectBeside(6, 15);
  expect(within(await box()).getByText("fato curto")).toBeInTheDocument();
  selectBeside(13, 15);
  expect(within(await box()).getByText("curto")).toBeInTheDocument();
  await press("Change the whole text instead");
  expect(screen.getByText(/^The whole text\./)).toBeInTheDocument();
  await press("en");
  await waitFor(() => expect(field()).toHaveValue("A **short** fact."));
  selectBeside(4, 9);
  await press("Shorter");
  await suggestion();
  expect(api.asked[0]?.selection).toEqual({
    start: 10,
    end: 15,
    words: "short",
  });
  await press("Use this");
  await waitFor(() =>
    expect(api.slides[0]?.texts.en?.body).toBe(
      "A <strong>Outras palavras</strong> fact.",
    ),
  );
});

// Scenario: Nothing changes until it is accepted
// Scenario: Try again
it("leaves the text alone and keeps what was asked", async () => {
  await open();
  await box();
  expect(screen.getByRole("button", { name: "Ask Bia" })).toBeDisabled();
  await userEvent.type(wanted(), " como um amigo ");
  await press("Ask Bia");
  await suggestion();
  expect(api.asked[0]).toMatchObject({
    wish: "other",
    feedback: "como um amigo",
    selection: { start: 0, words: "Um **fato** curto." },
  });
  await press("Try again");
  expect(wanted()).toHaveFocus();
  expect(wanted()).toHaveValue(" como um amigo ");

  await press("More direct");
  await suggestion();
  await press("Keep mine");
  expect(await box()).toHaveFocus();
  expect(field()).toHaveValue("Um **fato** curto.");
  expect(api.saves).toHaveLength(0);
  expect(api.asked).toHaveLength(2);
});

// Scenario: What was typed is saved first
// Scenario: The text changed meanwhile
it("asks about the text as typed, and drops a suggestion for another", async () => {
  await open(/^Title/);
  fireEvent.change(field(), { target: { value: "Quem é pago" } });
  await box();
  await press("Shorter");
  await suggestion();
  expect(api.asked[0]?.selection.words).toBe("Quem é pago");
  expect(api.asked[0]?.revision).toBe(2);
  fireEvent.change(field(), { target: { value: "Quem recebe hoje" } });
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "The text changed meanwhile",
  );
  expect(screen.queryByRole("button", { name: "Use this" })).toBeNull();
});

it("says so when saving moved the selected words", async () => {
  await open(/^Title/);
  fireEvent.change(field(), { target: { value: "Quem recebe" } });
  selectBeside(5, 11);
  fireEvent.change(field(), { target: { value: "  Quem recebe" } });
  selectBeside(7, 13);
  api.instead.save = () => {
    api.slides = api.slides.map((one) => ({
      ...one,
      texts: { ...one.texts, pt: { ...one.texts.pt, heading: "Quem recebe" } },
    }));
    api.instead.save = undefined;
    api.revision += 1;
    return HttpResponse.json(api.state());
  };
  await press("Shorter");
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "The text changed meanwhile",
  );
  expect(api.asked).toHaveLength(0);
});

const refusal = (code: string): object => ({
  detail: { code, slide_index: 1, issues: [] },
});

// Scenario: No suggestion
it.each([
  [422, refusal("no_suggestion"), "Bia found no wording"],
  [503, { detail: "writer_unavailable" }, "Bia cannot answer now"],
  [429, { error: "Rate Limit Exceeded" }, "Wait a minute"],
  [500, {}, "The request did not work"],
])("says why there is none after a %i", async (status, body, text) => {
  await open();
  await box();
  api.instead.reword = () => HttpResponse.json(body, { status });
  await press("Shorter");
  expect(await screen.findByRole("alert")).toHaveTextContent(text);
  expect(field()).toHaveValue("Um **fato** curto.");
});

it("leaves a changed draft and a run to the notices of the page", async () => {
  await open();
  await box();
  const conflict = (detail: string) => () =>
    HttpResponse.json({ detail }, { status: 409 });
  api.instead.reword = conflict("run_in_progress");
  await press("Shorter");
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Shorter" })).toBeEnabled(),
  );
  api.instead.reword = conflict("slide_draft_changed");
  await press("Shorter");
  expect(
    await screen.findByText(/Someone else changed these slides/),
  ).toBeInTheDocument();
});

it("asks nothing while the text cannot be saved", async () => {
  await open(/^Title/);
  api.instead.save = () => HttpResponse.json({}, { status: 500 });
  fireEvent.change(field(), { target: { value: "Quem é pago" } });
  await press("Shorter");
  await screen.findByText("Not saved");
  expect(api.asked).toHaveLength(0);
});

// Scenario: Nothing to ask on a locked slide
it("is not there while the slides are written or for an empty text", async () => {
  await open(/^Step 1/);
  expect(screen.queryByRole("region", { name: /^Ask/ })).toBeNull();
  await press(/^Main text/);
  await box();
  api.running = true;
  api.instead.save = () =>
    HttpResponse.json({ detail: "run_in_progress" }, { status: 409 });
  await press("Approve slide");
  await waitFor(() =>
    expect(screen.queryByRole("region", { name: /^Ask/ })).toBeNull(),
  );
});

// Scenario: The carousel moved on since the page last read it
it("asks about the slides there are now, not those read earlier", async () => {
  api.serve();
  const page = (
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />
  );
  const { rerender } = renderWithProviders(page);
  await screen.findByRole("heading", { name: "Seguro de vida" });
  rerender(<p>elsewhere</p>);

  api.stage = "finished";
  api.basedOn = "finished";
  api.approveAll();
  rerender(page);
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await press(/^Main text/);
  await press("Simpler");

  await suggestion();
  expect(api.asked).toHaveLength(1);
  expect(api.asked[0]).toMatchObject({ based_on: "finished" });
});

// Scenario: The files are still being made
it("opens by itself once the slides can be edited again", async () => {
  api.serve();
  const page = (
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />
  );
  const { rerender } = renderWithProviders(page);
  await screen.findByRole("heading", { name: "Seguro de vida" });
  rerender(<p>elsewhere</p>);

  api.instead.open = () =>
    HttpResponse.json(
      {
        detail: { code: "slides_not_ready", slide_index: null, issues: [] },
      },
      { status: 422 },
    );
  rerender(page);
  await screen.findByRole("alert");
  expect(screen.queryByRole("heading", { name: "Seguro de vida" })).toBeNull();

  delete api.instead.open;
  await screen.findByRole(
    "heading",
    { name: "Seguro de vida" },
    { timeout: RUNNING_POLL_MS * 2 },
  );
});
